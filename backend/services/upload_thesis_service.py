import re
import shutil
import tempfile
import uuid as uuid_lib
from io import BytesIO
from pathlib import Path
from uuid import UUID

import pymupdf
import pymupdf4llm
from fastapi import HTTPException, UploadFile
from markitdown import MarkItDown
from sqlalchemy.ext.asyncio import AsyncSession

from agents.extractor.thesis_extractor import ThesisExtractor
from models import Thesis, ThesisCreate, ThesisUpdate
from repositories.image_repository import ImageRepository
from services.base_service import BaseService
from services.file_service import FileService
from services.formatter.latex_formatter import LaTeXFormatter
from services.formatter.markdown_formatter import MarkdownFormatter
from services.image_uri_parser import ImageUriParser
from services.thesis_service import ThesisService
from utils import logger
from utils.config import Config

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
        file_service: FileService,
        config: Config,
    ):
        super().__init__()

        self._thesis_service = thesis_service
        self._image_uri_parser = image_uri_parser
        self._latex_formatter = latex_formatter
        self._markdown_formatter = markdown_formatter
        self._extractor = thesis_extractor
        self.file_service = file_service
        self.__config = config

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
    ) -> None:
        logger.debug(f"Starting background extraction for thesis: {thesis_id}")

        # 在背景任務中創建新的資料庫 session
        from containers import ApplicationContainer

        container = ApplicationContainer()
        database = container.database()

        async for db_session in database.get_session():
            try:
                extracted_thesis = None
                markdown_content = None
                temp_image_dir = None

                try:
                    # 轉換檔案為 Markdown
                    conversion_result = await self._convert_file_to_markdown(
                        filename,
                        file_content,
                    )

                    # 檢查是否為 PDF (返回 tuple)
                    if isinstance(conversion_result, tuple):
                        markdown_content, temp_image_dir = conversion_result

                        # 處理 pymupdf4llm 產生的圖片
                        markdown_content = await self._process_pymupdf4llm_images(
                            markdown_content,
                            temp_image_dir,
                            thesis_id,
                            db_session,
                        )

                    # 非 PDF 檔案, 使用 image_uri_parser 處理 base64 圖片
                    if not isinstance(conversion_result, tuple):
                        markdown_content = conversion_result
                        markdown_content = await self._image_uri_parser.convert(
                            markdown_content=markdown_content,
                            thesis_id=thesis_id,
                            db_session=db_session,
                        )

                    if self.__config.environment == "testing":
                        extracted_thesis = ThesisUpdate(
                            title=f"{filename} - 基準測試",
                            content=markdown_content,
                            authors=[],
                            keywords=[],
                            references=[],
                        )
                    else:
                        extracted_thesis = await self._extractor.extract_thesis_data(
                            markdown_content,
                        )

                        extracted_thesis = ThesisUpdate(
                            title=extracted_thesis.title,
                            content=markdown_content,
                            authors=extracted_thesis.authors,
                            keywords=extracted_thesis.keywords,
                            references=extracted_thesis.references,
                        )
                except Exception as e:
                    logger.exception(f"Extraction error for thesis {thesis_id}: {e!s}")

                    # 清理臨時資料夾 (如果存在)
                    if temp_image_dir and Path(temp_image_dir).exists():
                        shutil.rmtree(temp_image_dir, ignore_errors=True)

                    extracted_thesis = ThesisUpdate(
                        title=f"{filename} - 提取失敗",
                        content=f"內容提取過程中發生錯誤: {e!s}",
                        authors=[],
                        keywords=[],
                        references=[],
                    )

                await self._thesis_service.update_user_thesis(
                    db_session,
                    thesis_id,
                    extracted_thesis,
                    user_id,
                )

                logger.debug(f"Background extraction completed for thesis: {thesis_id}")

            except Exception as e:
                logger.exception(
                    f"Failed to process thesis extraction for {thesis_id}: {e!s}",
                )
                raise

    async def _convert_file_to_markdown(
        self,
        filename: str,
        file_content: bytes,
    ) -> str:
        is_pdf = filename.lower().endswith(".pdf")

        if is_pdf:
            return await self._convert_pdf_to_markdown_with_pymupdf4llm(
                filename,
                file_content,
            )

        # 使用 MarkItDown 處理其他檔案類型
        return await self._convert_with_markitdown(filename, file_content)

    async def _convert_with_markitdown(
        self,
        filename: str,
        file_content: bytes,
    ) -> str:
        """使用 MarkItDown 轉換非 PDF 檔案"""
        md = MarkItDown()
        file_stream = BytesIO(file_content)
        file_stream.name = filename

        converted_markdown = md.convert(file_stream, keep_data_uris=True)

        return self._normalize_markdown_content(converted_markdown.text_content)

    async def _convert_pdf_to_markdown_with_pymupdf4llm(
        self,
        filename: str,
        file_content: bytes,
    ) -> tuple[str, str]:
        """使用 pymupdf4llm 轉換 PDF 檔案, 並處理圖片.

        回傳 (markdown_content, temp_image_dir)
        """
        # 建立臨時資料夾存放 pymupdf4llm 產生的圖片
        temp_dir = tempfile.mkdtemp(prefix="pymupdf4llm_images_")

        try:
            # 開啟 PDF 文件
            pdf_stream = BytesIO(file_content)
            pdf_doc = pymupdf.open(stream=pdf_stream, filetype="pdf")

            logger.debug(
                "Converting PDF '%s' (%d pages) to Markdown...",
                filename,
                pdf_doc.page_count,
            )

            markdown_content = pymupdf4llm.to_markdown(
                pdf_doc,
                write_images=True,
                image_path=temp_dir,
                image_format="png",
                filename=filename,
            )

            logger.debug("PDF conversion completed successfully")

            pdf_doc.close()

            markdown_content = markdown_content.replace("\n\n\n", "\n")

            markdown_content = self._normalize_markdown_content(markdown_content)

            return markdown_content, temp_dir

        except Exception:
            logger.exception("PDF to Markdown conversion failed")
            # 清理臨時資料夾
            if Path(temp_dir).exists():
                shutil.rmtree(temp_dir, ignore_errors=True)
            raise

    async def _process_pymupdf4llm_images(
        self,
        markdown_content: str,
        temp_image_dir: str,
        thesis_id: UUID,
        db_session: AsyncSession,
    ) -> str:
        """處理 pymupdf4llm 產生的圖片, 遷移到正式儲存位置並更新 markdown 路徑"""
        if not Path(temp_image_dir).exists():
            return markdown_content

        image_repo = ImageRepository(db_session)
        image_pattern = re.compile(r"!\[([^\]]*)\]\(([^)]+)\)", re.MULTILINE)

        processed_content = markdown_content

        # 找出所有圖片引用
        matches = list(image_pattern.finditer(markdown_content))

        if not matches:
            # 沒有圖片, 清理臨時資料夾
            shutil.rmtree(temp_image_dir, ignore_errors=True)
            return markdown_content

        self.logger.debug(
            "Found %d images from pymupdf4llm, processing...",
            len(matches),
        )

        # 從後往前替換, 避免位置偏移
        for idx, match in enumerate(reversed(matches)):
            image_index = len(matches) - idx
            alt_text = match.group(1) or f"圖{image_index}"
            image_path = match.group(2)

            # 構建完整的圖片檔案路徑
            # pymupdf4llm 產生的路徑可能是相對路徑
            if not Path(image_path).is_absolute():
                full_image_path = str(Path(temp_image_dir) / image_path)
            else:
                full_image_path = image_path

            # 檢查檔案是否存在
            if not Path(full_image_path).exists():
                self.logger.warning("Image file not found: %s", full_image_path)
                continue

            try:
                # 讀取圖片檔案
                with Path(full_image_path).open("rb") as f:
                    image_data = f.read()

                # 產生新的檔案名稱
                original_filename = Path(full_image_path).name
                file_ext = Path(original_filename).suffix or ".png"
                new_filename = f"pdf_image_{uuid_lib.uuid4().hex[:8]}{file_ext}"

                # 使用 FileService 儲存圖片
                saved_path = await self.file_service.save_image(
                    file=image_data,
                    filename=new_filename,
                    skip_size_check=True,
                )

                # 儲存到資料庫
                await image_repo.create(
                    alt=alt_text,
                    path=saved_path,
                    thesis_id=thesis_id,
                )

                # 產生圖片 URL
                image_url = self.file_service.path_to_url(saved_path)

                # 替換 markdown 中的圖片路徑
                new_image_tag = f"![{alt_text}]({image_url})"
                processed_content = (
                    processed_content[: match.start()]
                    + new_image_tag
                    + processed_content[match.end() :]
                )

                self.logger.debug(
                    "Image migrated: %s -> %s",
                    original_filename,
                    image_url,
                )

            except Exception:
                self.logger.exception("Failed to process image: %s", full_image_path)
                # 繼續處理其他圖片
                continue

        # 清理臨時資料夾
        shutil.rmtree(temp_image_dir, ignore_errors=True)
        self.logger.debug("Image processing completed, temp directory cleaned up")

        return processed_content

    def _normalize_markdown_content(self, markdown_content: str) -> str:
        markdown_content = self._latex_formatter.format_latex(markdown_content)
        return self._markdown_formatter.format_markdown(markdown_content)
