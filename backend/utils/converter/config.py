from dataclasses import dataclass, field
from enum import Enum
from typing import Literal


class TemplateType(Enum):
    THESIS = "thesis"
    CONFERENCE = "conference"


CSL_STYLES = {
    "ieee": "/app/csl_styles/ieee.csl",
    "nature": "/app/csl_styles/nature.csl",
    "apa-numeric": "/app/csl_styles/apa-numeric.csl",
}


@dataclass(frozen=True)
class TemplateConfig:
    """模板配置基類"""

    template_name: str = TemplateType.THESIS.value
    document_class: str = "article"
    font_size: str = "12pt"
    line_stretch: str = "2.0"
    margin: str = "2.54cm"
    main_font: str = "Times New Roman"
    cjk_font: str = "AR PL UKai TW"
    enable_toc: bool = True
    toc_depth: int = 4
    section_numbering_depth: int = 4
    enable_section_numbering: bool = True
    class_options: list[str] = field(default_factory=list)
    header_includes: list[str] = field(
        default_factory=lambda: [
            # Basic packages - 基本包
            "\\usepackage{titlesec}",
            "\\usepackage{indentfirst}",
            "\\usepackage{calc}",  # Math calculation support
            # Font related - 字體相關
            "\\usepackage{fontspec}",
            "\\usepackage{xeCJK}",
            "\\usepackage{microtype}",  # Font micro-tuning, improve typesetting
            # Image processing - 圖片處理
            "\\usepackage{graphicx}",  # Image processing package
            "\\usepackage{float}",  # Float control
            "\\usepackage{adjustbox}",  # Auto-adjust image size
            "\\usepackage{rotating}",  # Handle large image rotation
            "\\usepackage{pdflscape}",  # Handle image rotation
            # Table processing - 表格處理
            "\\usepackage{longtable}",  # Long table support
            "\\usepackage{booktabs}",  # Professional table style
            "\\usepackage{array}",  # Enhanced table functionality
            "\\usepackage{tabularx}",  # Auto-adjust table width
            "\\usepackage{ltablex}",  # Combine longtable and tabularx
            # Text layout - 文本佈局
            "\\usepackage{ragged2e}",  # Improve paragraph layout
            "\\usepackage{parskip}",
            # Hyperlinks and URLs - 超鏈接和 URL
            "\\usepackage{url}",  # URL processing
            "\\usepackage{seqsplit}",  # Handle long words and URLs
            "\\usepackage{hyperref}",  # Hyperlink support (must load last)
            # Placeins - 浮動體定位
            "\\usepackage{placeins}",
            # Custom settings - 自定義設置
            # Image auto-adjust settings - 圖片自動調整設置
            "\\setkeys{Gin}{width=\\linewidth,totalheight=\\textheight,keepaspectratio}",
            "\\setkeys{Gin}{width=\\linewidth,height=0.8\\textheight,keepaspectratio}",
            # Float optimization - 浮動體優化
            "\\renewcommand{\\floatpagefraction}{0.8}",
            "\\renewcommand{\\textfraction}{0.1}",
            "\\renewcommand{\\topfraction}{0.9}",
            "\\renewcommand{\\bottomfraction}{0.9}",
            # Table optimization - 表格優化
            "\\keepXColumns",  # Keep X columns width
            "\\renewcommand{\\tabularxcolumn}[1]{>{\\centering\\arraybackslash\\RaggedRight}X}",
            "\\newcolumntype{Y}{>{\\centering\\arraybackslash\\RaggedRight}X}",
            # URL breaks handling - URL 斷行處理
            "\\def\\UrlBreaks{\\do\\a\\do\\b\\do\\c\\do\\d\\do\\e\\do\\f\\do\\g\\do\\h\\do\\i\\do\\j\\do\\k\\do\\l\\do\\m\\do\\n\\do\\o\\do\\p\\do\\q\\do\\r\\do\\s\\do\\t\\do\\u\\do\\v\\do\\w\\do\\x\\do\\y\\do\\z\\do\\A\\do\\B\\do\\C\\do\\D\\do\\E\\do\\F\\do\\G\\do\\H\\do\\I\\do\\J\\do\\K\\do\\L\\do\\M\\do\\N\\do\\O\\do\\P\\do\\Q\\do\\R\\do\\S\\do\\T\\do\\U\\do\\V\\do\\W\\do\\X\\do\\Y\\do\\Z\\do\\.\\do\\@\\do\\\\\\do\\/\\do\\!\\do\\-\\do\\:\\do\\_\\do\\?\\do\\=\\do\\&\\do\\$\\do\\%\\do\\#\\do\\~\\do\\{\\do\\}}",
            # Paragraph layout - 段落佈局
            "\\setlength{\\parindent}{1.27cm}",
            "\\setlength{\\parskip}{0.5em}",
            "\\setlength{\\extrarowheight}{2pt}",
            "\\setlength{\\tabcolsep}{6pt}",
            # Font settings - 字體設置
            "\\setCJKmainfont[AutoFakeBold=true]{AR PL UKai TW}",
            # Table of contents - 目錄設置
            "\\AtBeginDocument{\\renewcommand{\\contentsname}{目錄}}",
            # Section formatting - 章節格式
            "\\titleformat{\\section}{\\fontsize{12}{14.4}\\selectfont\\bfseries}{\\thesection}{1em}{}",
            "\\titleformat{\\subsection}{\\fontsize{12}{14.4}\\selectfont\\bfseries}{\\thesubsection}{1em}{}",
            "\\titleformat{\\subsubsection}{\\fontsize{12}{14.4}\\selectfont\\bfseries}{\\thesubsubsection}{1em}{}",
            # Text layout optimization - 文本佈局優化
            "\\RaggedRight",
            "\\sloppy",
            "\\hbadness=10000",
            "\\tolerance=1000",
            # Float barrier - 浮動體屏障
            "\\FloatBarrier",
        ],
    )


@dataclass(frozen=True)
class ThesisTemplate(TemplateConfig):
    """基本論文模板"""


@dataclass(frozen=True)
class ConferenceTemplate(TemplateConfig):
    """會議論文模板"""

    template_name: str = TemplateType.CONFERENCE.value
    font_size: str = "10pt"
    enable_toc: bool = False
    toc_depth: int = 2
    margin: str = "1.9cm"
    line_stretch: str = "1.0"
    section_numbering_depth: int = 3
    class_options: list[str] = field(default_factory=lambda: ["twocolumn"])
    header_includes: list[str] = field(
        default_factory=lambda: [
            *TemplateConfig().header_includes,
            "\\usepackage{balance}",
            "\\setkeys{Gin}{width=\\columnwidth,totalheight=\\textheight,keepaspectratio}",
        ],
    )


class TemplateConfigFactory:
    @classmethod
    def get_template_config(
        cls,
        template_name: Literal["thesis", "conference"],
    ) -> TemplateConfig:
        match template_name:
            case "thesis":
                return ThesisTemplate()
            case "conference":
                return ConferenceTemplate()
