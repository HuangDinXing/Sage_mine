# PDF轉換樣板配置

from dataclasses import dataclass
from typing import Any, Dict, List, Optional


# === 常量定義 ===
class TemplateType:
    THESIS = "thesis"
    CONFERENCE = "conference"


# === CSL 樣式配置 ===
CSL_STYLES = {
    "ieee": "/app/csl_styles/ieee.csl",
    "nature": "/app/csl_styles/nature.csl",
    "apa-numeric": "/app/csl_styles/apa-numeric.csl",
}


# === 基礎配置類 ===
@dataclass
class PandocConfig:
    """Pandoc 轉換配置"""

    filters: List[str]
    resource_paths: List[str]
    enable_citeproc: bool = True
    reference_location: str = "block"
    enable_reference_links: bool = True
    verbose: bool = False
    log_file: Optional[str] = None
    fail_if_warnings: bool = False

    def get_base_args(self) -> List[str]:
        args: List[str] = ["--standalone"]

        for filter_name in self.filters:
            args.extend(["--filter", filter_name])

        if self.enable_citeproc:
            args.append("--citeproc")

        if self.resource_paths:
            args.extend(["--resource-path", ":".join(self.resource_paths)])

        args.extend(["--reference-location", self.reference_location])

        if self.enable_reference_links:
            args.append("--reference-links")

        if self.verbose:
            args.append("--verbose")

        if self.log_file:
            args.extend(["--log", self.log_file])

        if self.fail_if_warnings:
            args.append("--fail-if-warnings")

        return args


@dataclass
class CrossRefConfig:
    """交叉引用配置"""

    figure_title: str = "Figure"
    table_title: str = "Table"
    equation_title: str = "Equation"
    auto_section_labels: bool = True
    number_sections: bool = True

    def to_variables(self) -> Dict[str, Any]:
        return {
            "figureTitle": self.figure_title,
            "tableTitle": self.table_title,
            "figPrefix": self.figure_title,
            "tblPrefix": self.table_title,
            "eqnPrefix": self.equation_title,
            "autoSectionLabels": self.auto_section_labels,
            "numberSections": self.number_sections,
        }


@dataclass
class TemplateConfig:
    """模板配置基類"""

    template_name: str

    # 文檔設定
    document_class: str = "article"
    font_size: str = "12pt"
    line_stretch: str = "2.0"          # 默認雙倍行距，符合學術標準
    margin: str = "2.54cm"             # 默認使用 Thesis Template 的邊距

    # 字體設定
    main_font: str = "Times New Roman"
    cjk_font: str = "AR PL UKai TW"

    # 目錄設定
    enable_toc: bool = True
    toc_depth: int = 4                 # 默認 4 層深度，符合 Thesis Template

    # 章節編號
    section_numbering_depth: int = 4   # 默認 4 層編號深度
    enable_section_numbering: bool = True

    # LaTeX 樣式
    class_options: List[str] = None
    header_includes: List[str] = None

    def __post_init__(self) -> None:
        if self.class_options is None:
            self.class_options = []
        if self.header_includes is None:
            self.header_includes = self._get_default_header_includes()

    def _get_default_header_includes(self) -> List[str]:
        return [
            "\\usepackage{titlesec}",
            "\\usepackage{fontspec}",
            "\\usepackage{xeCJK}",
            "\\usepackage{indentfirst}",
            "\\setlength{\\parindent}{1.27cm}",
            "\\setlength{\\parskip}{0.5em}",
            "\\setCJKmainfont[AutoFakeBold=true]{AR PL UKai TW}",
            "\\AtBeginDocument{\\renewcommand{\\contentsname}{目錄}}",
            "\\titleformat{\\section}{\\fontsize{12}{14.4}\\selectfont\\bfseries}{\\thesection}{1em}{}",
            "\\titleformat{\\subsection}{\\fontsize{12}{14.4}\\selectfont\\bfseries}{\\thesubsection}{1em}{}",
            "\\titleformat{\\subsubsection}{\\fontsize{12}{14.4}\\selectfont\\bfseries}{\\thesubsubsection}{1em}{}",
        ]

    def to_pandoc_variables(self) -> Dict[str, Any]:
        """轉換為 Pandoc 變數"""
        variables: Dict[str, Any] = {
            "fontsize": self.font_size,
            "linestretch": self.line_stretch,
            "mainfont": self.main_font,
            "CJKmainfont": self.cjk_font,
            "secnumdepth": self.section_numbering_depth,
            "documentclass": self.document_class,
            "geometry": f"margin={self.margin}",
            "classoption": self.class_options,
        }

        return variables


# === 具體模板實現 ===
class ThesisTemplate(TemplateConfig):
    """基本論文模板"""

    def __init__(self) -> None:
        super().__init__(
            template_name=TemplateType.THESIS,
            font_size="12pt",
            enable_toc=True,
            toc_depth=4,                  # 符合 template.md 的 4 層深度
            margin="2.54cm",
            line_stretch="2.0",
            section_numbering_depth=4,    # 明確設定為 4 層編號深度
        )


class ConferenceTemplate(TemplateConfig):
    """會議論文模板"""

    def __init__(self) -> None:
        super().__init__(
            template_name=TemplateType.CONFERENCE,
            font_size="10pt",
            enable_toc=False,
            toc_depth=2,                  # 符合 template.md 規範（雖然未啟用）
            margin="1.9cm",
            line_stretch="1.0",
            section_numbering_depth=3,    # 明確設定為 3 層編號深度
            class_options=["twocolumn"],
        )

    def _get_default_header_includes(self) -> List[str]:
        includes = super()._get_default_header_includes()
        includes.extend(
            [
                "\\usepackage{float}",
                "\\usepackage{array}",
                "\\usepackage{balance}",      # 雙欄平衡，符合 template.md 規範
            ]
        )
        return includes


# === 模板工廠 ===
class TemplateFactory:
    """模板工廠類"""

    _templates: Dict[str, type[TemplateConfig]] = {
        TemplateType.THESIS: ThesisTemplate,
        TemplateType.CONFERENCE: ConferenceTemplate,
    }

    @classmethod
    def create_template(cls, template_name: str) -> TemplateConfig:
        if template_name not in cls._templates:
            raise ValueError(f"未知的模板名稱: {template_name}")

        return cls._templates[template_name]()

    @classmethod
    def get_available_templates(cls) -> List[str]:
        return list(cls._templates.keys())


# === 配置管理器 ===
class ConfigManager:
    """統一的配置管理器"""

    def __init__(self) -> None:
        self.pandoc_config = PandocConfig(
            filters=["pandoc-crossref"],
            resource_paths=["./", "./images/", "./files/images/"],
        )
        self.default_csl_style = "ieee"

    def get_csl_file(self, style: str) -> str:
        return CSL_STYLES.get(style, CSL_STYLES[self.default_csl_style])

    def create_crossref_config(
        self,
        figure_prefix: str = "Figure",
        table_prefix: str = "Table",
        equation_prefix: str = "Equation",
    ) -> CrossRefConfig:
        return CrossRefConfig(
            figure_title=figure_prefix,
            table_title=table_prefix,
            equation_title=equation_prefix,
        )


# === 全域配置實例 ===
config_manager = ConfigManager()
