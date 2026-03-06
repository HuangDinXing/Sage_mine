from __future__ import annotations

from typing import ClassVar

from utils.exporter.render.base import DocumentRenderer, RenderProcessor
from utils.exporter.render.processors.reference_section import ReferenceSectionProcessor
from utils.exporter.render.processors.title import ThesisTitleProcessor

# ntuthesis handles: geometry (top=2cm, left=3cm, bottom=3cm, right=3cm),
# xeCJK, a4paper, 12pt, and double line spacing.
_THESIS_HEADER_INCLUDES: list[str] = [
    # Basic packages
    "\\usepackage{calc}",
    # Font related (fontspec needed for \\setmainfont; xeCJK loaded by ntuthesis)
    "\\usepackage{fontspec}",
    "\\usepackage{microtype}",
    # Image processing
    "\\usepackage{graphicx}",
    "\\usepackage{float}",
    "\\usepackage{adjustbox}",
    "\\usepackage{rotating}",
    "\\usepackage{pdflscape}",
    # Table processing
    "\\usepackage{booktabs}",
    "\\usepackage{array}",
    "\\usepackage{ltablex}",  # internally loads longtable and tabularx
    # Text layout
    "\\usepackage{ragged2e}",
    # Hyperlinks and URLs
    "\\usepackage{xurl}",  # URL line breaking (hyperref loaded by Pandoc)
    # Float barriers
    "\\usepackage{placeins}",
    # Image auto-adjust settings
    "\\setkeys{Gin}{width=\\linewidth,height=0.8\\textheight,keepaspectratio}",
    # Float optimization
    "\\renewcommand{\\floatpagefraction}{0.8}",
    "\\renewcommand{\\textfraction}{0.1}",
    "\\renewcommand{\\topfraction}{0.9}",
    "\\renewcommand{\\bottomfraction}{0.9}",
    # Table optimization
    "\\keepXColumns",
    "\\renewcommand{\\tabularxcolumn}[1]{>{\\centering\\arraybackslash\\RaggedRight}X}",
    "\\newcolumntype{Y}{>{\\centering\\arraybackslash\\RaggedRight}X}",
    "\\setlength{\\extrarowheight}{2pt}",
    "\\setlength{\\tabcolsep}{6pt}",
    # Font settings (ntuthesis loads xeCJK but does not set specific fonts)
    "\\setmainfont{Times New Roman}",
    "\\setCJKmainfont[AutoFakeBold=true]{DFKai-SB}",
    # Text layout optimization
    "\\RaggedRight",
    "\\sloppy",
    "\\hbadness=10000",
    "\\tolerance=1000",
]


class ThesisRenderer(DocumentRenderer):
    document_class: ClassVar[str] = "ntuthesis"
    header_includes: ClassVar[list[str]] = list(_THESIS_HEADER_INCLUDES)

    def _get_processors(self) -> list[RenderProcessor]:
        return [
            ThesisTitleProcessor(),
            ReferenceSectionProcessor(),
        ]
