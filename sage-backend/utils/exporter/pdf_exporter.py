import os
from pathlib import Path

from pypandoc import convert_text  # type: ignore[import-untyped]

from schemas import ThesisResponse
from utils.exporter.base import Exporter, ExportError
from utils.file_util import FileUtil
from utils.logging_config import get_logger

_CLS_DIR = str(Path(__file__).parent / "cls")
_PANDOC_CONFIGS_DIR = Path(__file__).parent / "pandoc_configs"

logger = get_logger(__name__)


class PdfExporter(Exporter):
    file_dir: str = "/app/files/pdfs"

    def __init__(self) -> None:
        Path(self.file_dir).mkdir(parents=True, exist_ok=True)
        os.environ["TEXINPUTS"] = f"{_CLS_DIR}:{os.environ.get('TEXINPUTS', '')}"

    def export(self, content_with_metadata: str, thesis: ThesisResponse) -> str:
        logger.info("pdf_export_started", thesis_id=str(thesis.id))

        output_file_path = self._create_file_path()

        template = thesis.thesis_settings.template_name
        defaults_file = _PANDOC_CONFIGS_DIR / f"{template}.yaml"
        template_file = _PANDOC_CONFIGS_DIR / f"{template}.latex"

        extra_args = [f"--defaults={defaults_file}"]
        if template_file.exists():
            extra_args.append(f"--template={template_file}")

        try:
            convert_text(
                content_with_metadata,
                "pdf",
                format="markdown-raw_tex",
                outputfile=output_file_path,
                extra_args=extra_args,
            )
        except OSError as e:
            logger.exception(
                "pdf_export_pandoc_not_found",
                thesis_id=str(thesis.id),
                error=str(e),
            )
            msg = f"Pandoc not found for thesis {thesis.id}"
            raise ExportError(msg) from e
        except RuntimeError as e:
            logger.exception(
                "pdf_export_pandoc_failed",
                thesis_id=str(thesis.id),
                error=str(e),
            )
            msg = f"Pandoc failed for thesis {thesis.id}"
            raise ExportError(msg) from e

        if not Path(output_file_path).exists():
            msg = f"Thesis {thesis.id} PDF export failed"
            raise ExportError(msg)

        logger.info("pdf_export_completed", thesis_id=str(thesis.id))

        return output_file_path

    def _create_file_path(self) -> str:
        filename = FileUtil.generate_random_filename("pdf")

        output_file_path = f"{self.file_dir}/{filename}"

        Path(output_file_path).parent.mkdir(parents=True, exist_ok=True)

        return output_file_path
