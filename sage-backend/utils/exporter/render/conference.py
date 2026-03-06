from __future__ import annotations

from typing import ClassVar

from utils.exporter.render.base import DocumentRenderer, RenderProcessor
from utils.exporter.render.processors.reference_section import ReferenceSectionProcessor
from utils.exporter.render.processors.title import ConferenceTitleProcessor

# IEEEtran handles: margins, twocolumn, font size, line spacing, paragraph
# indentation/spacing, float params, section formatting, and column balancing.
_CONFERENCE_HEADER_INCLUDES: list[str] = [
    # Basic packages (titlesec/indentfirst/geometry omitted: handled by IEEEtran)
    "\\usepackage{calc}",
    # Font related
    "\\usepackage{fontspec}",
    "\\usepackage{xeCJK}",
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
    "\\usepackage{tabularx}",
    # Hyperlinks and URLs
    "\\usepackage{xurl}",  # URL line breaking (hyperref loaded by Pandoc)
    # Float barriers
    "\\usepackage{placeins}",
    # Image auto-adjust settings
    "\\setkeys{Gin}{width=\\columnwidth,totalheight=\\textheight,keepaspectratio}",
    # Table optimization
    "\\renewcommand{\\tabularxcolumn}[1]{>{\\centering\\arraybackslash\\raggedright}X}",
    "\\newcolumntype{Y}{>{\\centering\\arraybackslash\\raggedright}X}",
    "\\setlength{\\extrarowheight}{2pt}",
    "\\setlength{\\tabcolsep}{6pt}",
    # Font settings (XeLaTeX does not inherit IEEEtran's Times automatically)
    "\\setmainfont{Times New Roman}",
    "\\setCJKmainfont[AutoFakeBold=true]{DFKai-SB}",
    # longtable workaround: pandoc always emits \begin{longtable}, but longtable is
    # incompatible with IEEEtran's two-column mode. Redefine it to wrap the original
    # longtable in \onecolumn/\twocolumn so it runs in single-column mode.
    # Placed directly in preamble (not in \AtBeginDocument) to avoid # doubling issues
    # with pandoc's raw latex block handling. Pandoc loads longtable before header-includes.
    "\\let\\LTorig\\longtable",
    "\\let\\LTorigend\\endlongtable",
    "\\renewenvironment{longtable}[2][c]{\\onecolumn\\LTorig[#1]{#2}}{\\LTorigend\\twocolumn}",
]


class ConferenceRenderer(DocumentRenderer):
    document_class: ClassVar[str] = "IEEEtran"
    enable_toc: ClassVar[bool] = False
    class_options: ClassVar[list[str]] = ["conference"]
    header_includes: ClassVar[list[str]] = list(_CONFERENCE_HEADER_INCLUDES)

    def _get_processors(self) -> list[RenderProcessor]:
        return [
            ConferenceTitleProcessor(),
            ReferenceSectionProcessor(),
        ]
