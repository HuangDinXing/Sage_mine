from pathlib import Path

from pypandoc import convert_text  # type: ignore[import-untyped]

from schemas import ThesisResponse
from utils.exporter.base import Exporter, ExportError
from utils.file_util import FileUtil
from utils.logging_config import get_logger

logger = get_logger(__name__)

_TEMPLATES_DIR = Path(__file__).parent / "docx_templates"
_TEMPLATE_FILES = {
    "thesis": str(_TEMPLATES_DIR / "thesis_template.docx"),
    "conference": str(_TEMPLATES_DIR / "conference_template.docx"),
}


class TemplateNotFoundError(ExportError):
    """Raised when the specified template is not found."""

    def __init__(self, template_name: str, thesis_id: str) -> None:
        super().__init__(f"Template '{template_name}' not found for thesis {thesis_id}")


class DocxExporter(Exporter):
    file_dir: str = "/app/files/docx"

    def __init__(self) -> None:
        Path(self.file_dir).mkdir(parents=True, exist_ok=True)

    def export(self, content_with_metadata: str, thesis: ThesisResponse) -> str:
        logger.info("docx_export_started", thesis_id=str(thesis.id))

        output_file_path = self._create_file_path()
        template_path = _TEMPLATE_FILES.get(thesis.thesis_settings.template_name)

        if not template_path or not Path(template_path).exists():
            raise TemplateNotFoundError(
                thesis.thesis_settings.template_name,
                str(thesis.id),
            )

        try:
            convert_text(
                content_with_metadata,
                "docx",
                format="markdown",
                outputfile=output_file_path,
                extra_args=[
                    "--standalone",
                    "--citeproc",
                    "--resource-path",
                    "./:./images/:./files/images/",
                    "--reference-doc",
                    template_path,
                ],
                filters=["pandoc-crossref"],
            )
        except OSError as e:
            logger.exception(
                "docx_export_pandoc_not_found",
                thesis_id=str(thesis.id),
                error=str(e),
            )
            msg = f"Pandoc not found for thesis {thesis.id}"

            raise ExportError(msg) from e
        except RuntimeError as e:
            logger.exception(
                "docx_export_pandoc_failed",
                thesis_id=str(thesis.id),
                error=str(e),
            )
            msg = f"Pandoc failed for thesis {thesis.id}"

            raise ExportError(msg) from e

        if not Path(output_file_path).exists():
            msg = f"Thesis {thesis.id} DOCX export failed"
            raise ExportError(msg)

        logger.info("docx_export_completed", thesis_id=str(thesis.id))

        return output_file_path

    def _create_file_path(self) -> str:
        filename = FileUtil.generate_random_filename("docx")

        output_file_path = f"{self.file_dir}/{filename}"

        Path(output_file_path).parent.mkdir(parents=True, exist_ok=True)

        return output_file_path
