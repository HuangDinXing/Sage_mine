from io import BytesIO
from uuid import UUID

from fastapi import HTTPException, UploadFile
from markitdown import MarkItDown
from sqlalchemy.ext.asyncio import AsyncSession

from agents.extractor.thesis_extractor import ThesisExtractor
from models import Thesis, ThesisCreate, ThesisUpdate
from services.base_service import BaseService
from services.formatter.latex_formatter import LaTeXFormatter
from services.formatter.markdown_formatter import MarkdownFormatter
from services.image_uri_parser import ImageUriParser
from services.thesis_service import ThesisService

MAX_FILE_SIZE_MB = 50 * 1024 * 1024  # max file size limit of 50MB
VALID_EXTENSIONS = (".docx", ".pdf")
VALID_FORMATS = [
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "application/pdf",
]


class UploadThesisService(BaseService):
    def __init__(
        self,
        thesis_service: ThesisService,
        image_uri_parser: ImageUriParser,
        markdown_formatter: MarkdownFormatter,
        latex_formatter: LaTeXFormatter,
        thesis_extractor: ThesisExtractor,
    ):
        super().__init__()

        self._thesis_service = thesis_service
        self._image_uri_parser = image_uri_parser
        self._latex_formatter = latex_formatter
        self._markdown_formatter = markdown_formatter
        self._extractor = thesis_extractor

    async def validate_file(self, file: UploadFile, file_content: bytes):
        if not file.filename.lower().endswith(VALID_EXTENSIONS):
            raise HTTPException(status_code=400, detail="不支援的檔案格式")

        if file.content_type not in VALID_FORMATS:
            raise HTTPException(
                status_code=400,
                detail="不支援的檔案類型",
            )

        if not file.filename:
            raise HTTPException(status_code=400, detail="檔案名稱不能為空")

        if len(file_content) > MAX_FILE_SIZE_MB:
            raise HTTPException(status_code=400, detail="檔案大小不能超過 50MB")

        if len(file_content) == 0:
            raise HTTPException(status_code=400, detail="檔案內容為空")

    async def create_initial_thesis(
        self,
        filename: str,
        user_id: UUID,
        db_session: AsyncSession,
    ) -> Thesis:
        return await self._thesis_service.create_thesis(
            db_session,
            ThesisCreate(
                title=filename,
                content="正在處理中...",
                authors=[],
                keywords=[],
                references=[],
            ),
            user_id,
        )

    async def process_thesis_extraction(
        self,
        filename: str,
        file_content: bytes,
        user_id: UUID,
        thesis_id: UUID,
        db_session: AsyncSession,
    ) -> None:
        self.logger.info(f"Starting background extraction for thesis: {thesis_id}")

        extracted_thesis = None
        markdown_content = None

        try:
            markdown_content = await self._convert_file_to_markdown(
                filename, file_content
            )

            markdown_content = await self._image_uri_parser.convert(
                markdown_content=markdown_content,
                thesis_id=thesis_id,
                db_session=db_session,
            )

            extracted_thesis = await self._extractor.extract_thesis_data(
                markdown_content
            )

            extracted_thesis = ThesisUpdate(
                title=extracted_thesis.title,
                content=markdown_content,
                authors=extracted_thesis.authors,
                keywords=extracted_thesis.keywords,
                references=extracted_thesis.references,
            )
        except Exception as e:
            self.logger.error(f"Extraction error for thesis {thesis_id}: {str(e)}")
            extracted_thesis = ThesisUpdate(
                title=f"{filename} - 提取失敗",
                content=f"內容提取過程中發生錯誤：{str(e)}",
                authors=[],
                keywords=[],
                references=[],
            )

        await self._thesis_service.update_user_thesis(
            thesis_id,
            extracted_thesis,
            user_id,
            db_session,
        )

        self.logger.info(f"Background extraction completed for thesis: {thesis_id}")

    async def _convert_file_to_markdown(
        self, filename: str, file_content: bytes
    ) -> str:
        md = MarkItDown()
        file_stream = BytesIO(file_content)
        file_stream.name = filename

        converted_markdown = md.convert(file_stream, keep_data_uris=True)

        return self._normalize_markdown_content(converted_markdown.text_content)

    def _normalize_markdown_content(self, markdown_content: str) -> str:
        markdown_content = self._latex_formatter.format_latex(markdown_content)
        markdown_content = self._markdown_formatter.format_markdown(markdown_content)

        return markdown_content
