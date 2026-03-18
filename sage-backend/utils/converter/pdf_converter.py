import asyncio
import shutil
import subprocess
from pathlib import Path

from utils.file_util import FileUtil
from utils.logging_config import get_logger

logger = get_logger(__name__)

PDF_DIR = Path("/app/files/pdfs")


class PdfConverter:
    """Convert or store documents as PDF files.

    - .docx files are converted to PDF via LibreOffice.
    - .pdf files are copied directly to storage.
    """

    async def store_as_pdf(self, file_path: Path) -> str | None:
        """Ensure a PDF version is stored and return its URL.

        Args:
            file_path: Path to the source file (.docx or .pdf).

        Returns:
            The URL of the stored PDF, or None if the operation fails.
        """
        ext = file_path.suffix.lower()

        if ext == ".docx":
            return await self._convert_docx_to_pdf(file_path)
        if ext == ".pdf":
            return await self._store_uploaded_pdf(file_path)

        return None

    async def _convert_docx_to_pdf(self, file_path: Path) -> str | None:
        try:
            PDF_DIR.mkdir(parents=True, exist_ok=True)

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
            output_path = PDF_DIR / filename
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
        try:
            PDF_DIR.mkdir(parents=True, exist_ok=True)

            filename = FileUtil.generate_random_filename("pdf")
            output_path = PDF_DIR / filename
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
