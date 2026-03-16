import asyncio
import shutil
import subprocess
import tempfile
from pathlib import Path
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from agents.extractor.thesis_extractor import ThesisExtractor
from db.database import Database
from models import ThesisCreateRequest, ThesisResponse, ThesisUpdateData
from models.image import ImageCreateData
from models.user.user_config import ConversionMode, UserConfigResponse
from repositories.image_repository import ImageRepository
from services.thesis_service import ThesisService
from services.user_config_service import UserConfigService
from utils.config import Config
from utils.file_to_markdown import FileToMarkdown
from utils.file_util import FileUtil
from utils.logging_config import get_logger

logger = get_logger(__name__)

_conversion_semaphore = asyncio.Semaphore(1)

MAX_FILE_SIZE_MB = 50 * 1024 * 1024  # max file size limit of 50MB
VALID_EXTENSIONS = (".docx", ".pdf")
VALID_FORMATS = [
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "application/pdf",
]


class UploadThesisService:
    def __init__(  # noqa: PLR0913
        self,
        thesis_service: ThesisService,
        thesis_extractor: ThesisExtractor,
        docling_converter: FileToMarkdown,
        marker_converter: FileToMarkdown,
        database: Database,
        config: Config,
        user_config_service: UserConfigService,
    ):
        self._thesis_service = thesis_service
        self._extractor = thesis_extractor
        self.__docling_converter = docling_converter
        self.__marker_converter = marker_converter
        self.__config = config
        self._database = database
        self._user_config_service = user_config_service

    def _get_converter(
        self,
        file_path: Path,
        user_config: UserConfigResponse,
    ) -> FileToMarkdown:
        if file_path.suffix.lower() == ".docx":
            return self.__docling_converter
        if user_config.conversion_mode == ConversionMode.MARKER:
            return self.__marker_converter
        return self.__docling_converter

    async def _convert_docx_to_pdf(self, file_path: Path) -> str | None:
        if file_path.suffix.lower() != ".docx":
            return None

        try:
            pdf_dir = Path("/app/files/pdfs")
            pdf_dir.mkdir(parents=True, exist_ok=True)

            # LibreOffice outputs to the same directory as the input file,
            # with the same basename but .pdf extension
            result = await asyncio.to_thread(
                subprocess.run,
                [
                    "soffice",
                    "--headless",
                    "--convert-to",
                    "pdf",
                    "--outdir",
                    str(file_path.parent),
                    str(file_path),
                ],
                capture_output=True,
                text=True,
                timeout=300,
            )

            if result.returncode != 0:
                logger.warning(
                    "docx_to_pdf_libreoffice_failed",
                    filename=file_path.name,
                    stderr=result.stderr,
                )
                return None

            # LibreOffice outputs {basename}.pdf in the outdir
            lo_output = file_path.with_suffix(".pdf")
            if not lo_output.exists():
                logger.warning(
                    "docx_to_pdf_output_missing",
                    filename=file_path.name,
                )
                return None

            # Move to final destination with a UUID filename
            filename = FileUtil.generate_random_filename("pdf")
            output_path = pdf_dir / filename
            shutil.move(str(lo_output), str(output_path))

            logger.info(
                "docx_to_pdf_conversion_completed",
                filename=file_path.name,
                output=str(output_path),
            )
            return FileUtil.absolute_to_url(str(output_path))
        except Exception:
            logger.exception(
                "docx_to_pdf_conversion_failed",
                filename=file_path.name,
            )
            return None

    async def _store_uploaded_pdf(self, file_path: Path) -> str | None:
        if file_path.suffix.lower() != ".pdf":
            return None

        try:
            pdf_dir = Path("/app/files/pdfs")
            pdf_dir.mkdir(parents=True, exist_ok=True)

            filename = FileUtil.generate_random_filename("pdf")
            output_path = pdf_dir / filename
            shutil.copy2(str(file_path), str(output_path))

            logger.info(
                "uploaded_pdf_stored",
                filename=file_path.name,
                output=str(output_path),
            )
            return FileUtil.absolute_to_url(str(output_path))
        except Exception:
            logger.exception(
                "uploaded_pdf_store_failed",
                filename=file_path.name,
            )
            return None

    async def _validate_file(self, file_path: Path) -> None:
        filename = file_path.name
        file_content = file_path.read_bytes()

        if file_path.suffix not in VALID_EXTENSIONS:
            msg = f"Unsupported file extension: {file_path.suffix}"
            raise ValueError(msg)

        if not filename:
            msg = "File name cannot be empty"
            raise ValueError(msg)

        if len(file_content) > MAX_FILE_SIZE_MB:
            msg = f"File size exceeds the maximum limit of {MAX_FILE_SIZE_MB / (1024 * 1024)} MB"
            raise ValueError(msg)

        if len(file_content) == 0:
            msg = "File content is empty"
            raise ValueError(msg)

    async def upload(self, file_path: Path, user_id: UUID) -> ThesisResponse:
        images: list[dict[str, str]] = []
        thesis = ThesisCreateRequest(title=file_path.name, content="")
        pdf_url: str | None = None

        try:
            await self._validate_file(file_path)

            pdf_url = await self._convert_docx_to_pdf(file_path)
            if pdf_url is None:
                pdf_url = await self._store_uploaded_pdf(file_path)

            async with self._database.get_session() as session:
                user_config = await self._user_config_service.get_or_create_config(
                    session,
                    user_id,
                )
            converter = self._get_converter(file_path, user_config)
            async with _conversion_semaphore:
                content, images = await converter.convert(file_path)

            async with self._database.get_session() as session:
                thesis = await self.extract_thesis_metadata(
                    file_path.name,
                    content,
                    session,
                    user_id,
                )
        except Exception as e:
            thesis = ThesisCreateRequest(
                title=f"{file_path.name} - Conversion Failed",
                content=str(e),
            )

            logger.exception(
                "thesis_upload_processing_failed",
                filename=file_path.name,
                user_id=str(user_id),
                error=str(e),
            )
        finally:
            result = await self.save_thesis(thesis, images, user_id)

            if result is None:
                msg = "Failed to save thesis to database"
                raise ValueError(msg)

            if pdf_url:
                result = await self._update_pdf_path(result, pdf_url)

            logger.info(
                "thesis_upload_completed",
                filename=file_path.name,
                user_id=str(user_id),
                thesis_id=str(result.id) if result else None,
            )

            # Cleanup temporary file (only if it's in temp directory)
            if file_path.exists():
                sys_temp = Path(tempfile.gettempdir())
                try:
                    file_path.resolve().relative_to(sys_temp.resolve())
                    # File is in temp directory, safe to delete
                    file_path.unlink()
                    # Remove unique upload directory if empty
                    parent = file_path.parent
                    if parent != sys_temp:
                        parent.rmdir()
                except (ValueError, OSError):
                    # File is not in temp directory, or dir not empty — don't delete
                    pass

        return result

    async def extract_thesis_metadata(
        self,
        filename: str,
        content: str,
        session: AsyncSession,
        user_id: UUID,
    ) -> ThesisCreateRequest:
        thesis = ThesisCreateRequest(title=filename, content=content)

        try:
            if self.__config.environment == "testing":
                thesis.title = f"{filename} - Test Mode"
            else:
                user_config = await self._user_config_service.get_or_create_config(
                    session,
                    user_id,
                )

                if user_config.provider_config is None:
                    thesis.title = f"{filename} - No LLM Provider Configured"
                    return thesis

                thesis_extraction = await self._extractor.extract_thesis_data(
                    content,
                    user_config.provider_config,
                )

                if thesis_extraction is None:
                    thesis.title = f"{filename} - Metadata Extraction Returned None"
                    return thesis

                thesis = ThesisCreateRequest(
                    title=thesis_extraction.title,
                    content=content,
                    authors=thesis_extraction.authors,
                    keywords=thesis_extraction.keywords,
                    references=thesis_extraction.references,
                )
        except Exception as e:
            logger.warning(
                "metadata_extraction_failed",
                filename=filename,
                content_length=len(content),
                error=str(e),
                user_id=str(user_id),
            )
            thesis.title = f"{filename} - Metadata Extraction Failed"

        return thesis

    async def _update_pdf_path(
        self,
        thesis: ThesisResponse,
        pdf_url: str,
    ) -> ThesisResponse:
        try:
            async with self._database.get_session() as session:
                update_data = ThesisUpdateData(
                    thesis_id=thesis.id,
                    pdf_path=pdf_url,
                )
                return await self._thesis_service.update_thesis(
                    session,
                    update_data,
                )
        except Exception:
            logger.warning(
                "docx_to_pdf_path_update_failed",
                thesis_id=str(thesis.id),
                pdf_url=pdf_url,
            )
            return thesis

    async def save_thesis(
        self,
        thesis: ThesisCreateRequest,
        images: list[dict[str, str]],
        user_id: UUID,
    ) -> ThesisResponse | None:
        created_thesis = None

        try:
            async with self._database.get_session() as db_session:
                created_thesis = await self._thesis_service.create_thesis(
                    db_session,
                    thesis,
                    user_id,
                )

                image_repo = ImageRepository(db_session)

                for image_data in images:
                    create_data = ImageCreateData(
                        alt=image_data["alt"],
                        path=image_data["url"],
                        thesis_id=created_thesis.id,
                    )
                    await image_repo.create(create_data)
        except Exception as e:
            logger.exception(
                "thesis_save_failed",
                thesis_title=thesis.title,
                images_count=len(images),
                user_id=str(user_id),
                error=str(e),
            )

            # Cleanup uploaded image files
            image_file_paths = [img["path"] for img in images]

            try:
                FileUtil.delete_files(image_file_paths)
            except Exception as cleanup_error:
                logger.warning(
                    "image_cleanup_failed",
                    files_count=len(image_file_paths),
                    error=str(cleanup_error),
                )

        return created_thesis
