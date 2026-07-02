import asyncio
import tempfile
from pathlib import Path
from uuid import UUID

import structlog

from agents.parser.thesis_parser import ThesisParser
from core.uow import UnitOfWork
from db.database import Database
from exceptions.exceptions import DocumentUploadError, ValidationError
from schemas import ThesisCreateRequest, ThesisResponse, ThesisUpdateData
from schemas.image import ImageCreateData
from services.thesis_service import ThesisService
from services.user_config_service import UserConfigService
from utils import Config
from utils.converter import PdfConverter
from utils.file_util import FileUtil
from utils.markdown_parser import ImageAsset, MarkdownParserFactory

logger = structlog.get_logger()

_conversion_semaphore = asyncio.Semaphore(1)

MAX_FILE_SIZE_BYTES = 50 * 1024 * 1024  # max file size limit of 50MB
VALID_EXTENSIONS = (".docx", ".pdf")


class UploadService:
    def __init__(
        self,
        thesis_parser: ThesisParser,
        markdown_parser_factory: MarkdownParserFactory,
        pdf_converter: PdfConverter,
        database: Database,
        config: Config,
    ):
        self._parser = thesis_parser
        self._markdown_parser_factory = markdown_parser_factory
        self._pdf_converter = pdf_converter
        self._database = database
        self._config = config

    async def upload(self, file_path: Path, user_id: UUID) -> ThesisResponse:
        filename = file_path.name

        try:
            self._validate_file(file_path)

            pdf_url = await self._pdf_converter.store_as_pdf(file_path)
            async with self._database.get_session() as session:
                uow = UnitOfWork(session)
                user_config_service = UserConfigService(uow)
                user_config = await user_config_service.get_or_create_config(
                    user_id,
                )

            parser = self._markdown_parser_factory.get_parser(
                file_path.suffix,
                user_config.conversion_mode,
            )
            async with _conversion_semaphore:
                content, images = await parser.parse(file_path)

            thesis = await self._build_thesis_request(
                filename,
                content,
                user_config.provider_config,
            )

            result = await self._save_thesis(thesis, images, user_id)

            if pdf_url:
                result = await self._update_pdf_path(result, pdf_url)

            logger.info(
                "thesis_upload_completed",
                filename=filename,
                user_id=str(user_id),
                thesis_id=str(result.id),
            )

            return result
        finally:
            self._cleanup_temp_file(file_path)

    async def _build_thesis_request(
        self,
        filename: str,
        content: str,
        provider_config: object | None,
    ) -> ThesisCreateRequest:
        if provider_config is None:
            return ThesisCreateRequest(
                title=f"{filename} - No LLM Provider Configured",
                content=content,
            )

        try:
            parsed = await self._parser.parse(content, provider_config)
        except Exception:
            # LLM extraction is best-effort enrichment; a failure must not discard
            # the already-converted content/images (parse raises, not returns None).
            logger.exception("thesis_parsing_failed_fallback", filename=filename)
            parsed = None

        if parsed is None:
            return ThesisCreateRequest(
                title=f"{filename} - Parsing Failed",
                content=content,
            )

        return ThesisCreateRequest(
            title=parsed.title,
            content=content,
            abstract=parsed.abstract,
            acknowledgement=parsed.acknowledgement,
            authors=parsed.authors,
            keywords=parsed.keywords,
            references=parsed.references,
        )

    async def _update_pdf_path(
        self,
        result: ThesisResponse,
        pdf_url: str,
    ) -> ThesisResponse:
        try:
            async with self._database.get_session() as session:
                uow = UnitOfWork(session)
                update_data = ThesisUpdateData(
                    thesis_id=result.id,
                    pdf_path=pdf_url,
                )
                thesis_service = ThesisService(
                    uow=uow,
                    config=self._config,
                    user_config_service=UserConfigService(uow),
                )
                return await thesis_service.update_thesis(
                    update_data,
                )
        except Exception:
            logger.warning(
                "docx_to_pdf_path_update_failed",
                thesis_id=str(result.id),
                pdf_url=pdf_url,
            )
            return result

    def _cleanup_temp_file(self, file_path: Path) -> None:
        if not file_path.exists():
            return
        sys_temp = Path(tempfile.gettempdir())

        try:
            file_path.resolve().relative_to(sys_temp.resolve())
            file_path.unlink()
            parent = file_path.parent
            if parent != sys_temp:
                parent.rmdir()
        except (ValueError, OSError):
            pass

    def _validate_file(self, file_path: Path) -> None:
        """Re-check what the upload route already validated (defence in depth)."""
        if file_path.suffix.lower() not in VALID_EXTENSIONS:
            msg = f"Unsupported file extension: {file_path.suffix}"
            raise ValidationError(msg)

        if not file_path.name:
            msg = "File name cannot be empty"
            raise ValidationError(msg)

        file_size = file_path.stat().st_size

        if file_size > MAX_FILE_SIZE_BYTES:
            msg = f"File size exceeds the maximum limit of {MAX_FILE_SIZE_BYTES // (1024 * 1024)} MB"
            raise ValidationError(msg)

        if file_size == 0:
            msg = "File content is empty"
            raise ValidationError(msg)

    async def _save_thesis(
        self,
        thesis: ThesisCreateRequest,
        images: list[ImageAsset],
        user_id: UUID,
    ) -> ThesisResponse:
        try:
            async with self._database.get_session() as session:
                uow = UnitOfWork(session)
                thesis_service = ThesisService(
                    uow=uow,
                    config=self._config,
                    user_config_service=UserConfigService(uow),
                )
                result = await thesis_service.create_thesis(
                    thesis,
                    user_id,
                )
                for image_data in images:
                    await uow.images.create(
                        ImageCreateData(
                            alt=image_data.alt,
                            path=image_data.url,
                            thesis_id=result.id,
                        ),
                    )
                return result
        except Exception as e:
            logger.exception(
                "thesis_save_failed",
                thesis_title=thesis.title,
                images_count=len(images),
                user_id=str(user_id),
                error=str(e),
            )
            try:
                FileUtil.delete_files([img.path for img in images])
            except Exception as cleanup_error:
                logger.warning(
                    "image_cleanup_failed",
                    files_count=len(images),
                    error=str(cleanup_error),
                )
            raise DocumentUploadError(message=f"Failed to save thesis: {e}") from e
