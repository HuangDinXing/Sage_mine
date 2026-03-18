import asyncio
import tempfile
from pathlib import Path
from uuid import UUID

from agents.parser.thesis_parser import ThesisParser
from db.database import Database
from models import ThesisCreateRequest, ThesisResponse, ThesisUpdateData
from models.image import ImageCreateData
from repositories.image_repository import ImageRepository
from services.thesis_service import ThesisService
from services.user_config_service import UserConfigService
from utils.converter import PdfConverter
from utils.file_util import FileUtil
from utils.logging_config import get_logger
from utils.markdown_parser import MarkdownParserFactory

logger = get_logger(__name__)

_conversion_semaphore = asyncio.Semaphore(1)

MAX_FILE_SIZE_MB = 50 * 1024 * 1024  # max file size limit of 50MB
VALID_EXTENSIONS = (".docx", ".pdf")


class UploadThesisService:
    def __init__(  # noqa: PLR0913
        self,
        thesis_service: ThesisService,
        thesis_parser: ThesisParser,
        markdown_parser_factory: MarkdownParserFactory,
        pdf_converter: PdfConverter,
        database: Database,
        user_config_service: UserConfigService,
    ):
        self._thesis_service = thesis_service
        self._parser = thesis_parser
        self._markdown_parser_factory = markdown_parser_factory
        self._pdf_converter = pdf_converter
        self._database = database
        self._user_config_service = user_config_service

    async def upload(self, file_path: Path, user_id: UUID) -> ThesisResponse:
        filename = file_path.name
        images: list[dict[str, str]] = []
        thesis = ThesisCreateRequest(title=filename, content="")
        pdf_url: str | None = None

        try:
            self._validate_file(file_path)

            # Store PDF and fetch user config
            pdf_url = await self._pdf_converter.store_as_pdf(file_path)
            async with self._database.get_session() as session:
                user_config = await self._user_config_service.get_or_create_config(
                    session,
                    user_id,
                )

            # Parse file to markdown
            parser = self._markdown_parser_factory.get_parser(
                file_path.suffix,
                user_config.conversion_mode,
            )
            async with _conversion_semaphore:
                content, images = await parser.parse(file_path)

            # Extract metadata via LLM
            thesis = ThesisCreateRequest(title=filename, content=content)
            if user_config.provider_config is None:
                thesis.title = f"{filename} - No LLM Provider Configured"
            else:
                parsed = await self._parser.parse(
                    content,
                    user_config.provider_config,
                )
                if parsed is None:
                    thesis.title = f"{filename} - Parsing Returned None"
                else:
                    thesis = ThesisCreateRequest(
                        title=parsed.title,
                        content=content,
                        abstract=parsed.abstract,
                        acknowledgement=parsed.acknowledgement,
                        authors=parsed.authors,
                        keywords=parsed.keywords,
                        references=parsed.references,
                    )
        except Exception as e:
            thesis = ThesisCreateRequest(
                title=f"{filename} - Conversion Failed",
                content=str(e),
            )
            logger.exception(
                "thesis_upload_processing_failed",
                filename=filename,
                user_id=str(user_id),
                error=str(e),
            )

        finally:
            result = await self._save_thesis(thesis, images, user_id)

            if result is None:
                msg = "Failed to save thesis to database"
                raise ValueError(msg)

            # Update PDF path
            if pdf_url:
                try:
                    async with self._database.get_session() as session:
                        update_data = ThesisUpdateData.model_validate(
                            {
                                **result.model_dump(),
                                "thesis_id": result.id,
                                "pdf_path": pdf_url,
                            },
                        )
                        result = await self._thesis_service.update_thesis(
                            session,
                            update_data,
                        )
                except Exception:
                    logger.warning(
                        "docx_to_pdf_path_update_failed",
                        thesis_id=str(result.id),
                        pdf_url=pdf_url,
                    )

            logger.info(
                "thesis_upload_completed",
                filename=filename,
                user_id=str(user_id),
                thesis_id=str(result.id),
            )

            # Cleanup temporary file (only if it's in temp directory)
            if file_path.exists():
                sys_temp = Path(tempfile.gettempdir())
                try:
                    file_path.resolve().relative_to(sys_temp.resolve())
                    file_path.unlink()
                    parent = file_path.parent
                    if parent != sys_temp:
                        parent.rmdir()
                except (ValueError, OSError):
                    pass

        return result

    def _validate_file(self, file_path: Path) -> None:
        if file_path.suffix not in VALID_EXTENSIONS:
            msg = f"Unsupported file extension: {file_path.suffix}"
            raise ValueError(msg)

        if not file_path.name:
            msg = "File name cannot be empty"
            raise ValueError(msg)

        file_size = file_path.stat().st_size

        if file_size > MAX_FILE_SIZE_MB:
            msg = f"File size exceeds the maximum limit of {MAX_FILE_SIZE_MB / (1024 * 1024)} MB"
            raise ValueError(msg)

        if file_size == 0:
            msg = "File content is empty"
            raise ValueError(msg)

    async def _save_thesis(
        self,
        thesis: ThesisCreateRequest,
        images: list[dict[str, str]],
        user_id: UUID,
    ) -> ThesisResponse | None:
        try:
            async with self._database.get_session() as session:
                result = await self._thesis_service.create_thesis(
                    session,
                    thesis,
                    user_id,
                )
                image_repo = ImageRepository(session)
                for image_data in images:
                    await image_repo.create(
                        ImageCreateData(
                            alt=image_data["alt"],
                            path=image_data["url"],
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
                FileUtil.delete_files([img["path"] for img in images])
            except Exception as cleanup_error:
                logger.warning(
                    "image_cleanup_failed",
                    files_count=len(images),
                    error=str(cleanup_error),
                )
            return None
