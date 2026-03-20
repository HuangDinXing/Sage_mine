import asyncio
import statistics
from collections.abc import Sequence
from dataclasses import dataclass
from itertools import pairwise
from pathlib import Path
from typing import Any

import pdfplumber
from langchain.tools import ToolRuntime, tool
from pdfplumber.page import Page
from pydantic import BaseModel, Field

from agents.common.context import AgentContext
from schemas.thesis.thesis import ThesisResponse

# =============================================================================
# Constants
# =============================================================================

INDENTATION_TOLERANCE: float = 5.0
FONT_SIZE_CHANGE_THRESHOLD: float = 1.0
DEFAULT_LINE_HEIGHT: float = 12.0
DEDUPE_TOLERANCE: float = 1.0

READ_THESIS_STYLE_DESC = """\
Extract paragraph and font style information from the thesis PDF.

Use this tool when:
- Checking font sizes used in the document
- Identifying font families used in paragraphs
- Understanding the paragraph structure of the document

Returns structured style metadata including:
- Paragraph text preview (first 20 characters)
- Font summary (font name and size in pt) for each paragraph
- Page number where each paragraph is located

Requirements:
- Thesis must have a valid `pdf_path` set
- The PDF file must exist at the specified path

Note: This tool extracts basic paragraph and font information. \
For detailed layout analysis (margins, spacing), use other specialized tools."""


# =============================================================================
# Configuration
# =============================================================================


@dataclass(frozen=True)
class StyleReaderConfig:
    """樣式讀取器配置參數"""

    y_tolerance: float = 3.0
    x_tolerance: float = 3.0
    paragraph_spacing_factor: float = 1.8


class ParagraphStyle(BaseModel):
    text: str = Field(..., description="段落文字預覽(最多20字, 超過則截斷為'...')")
    font_summary: list[str] = Field(
        default_factory=list,
        description="段落中使用的字體名稱列表 (格式: '字體名稱 (字體大小pt)')",
    )
    page_number: int = Field(..., ge=1, description="段落所在的頁碼(1-based)")


class ThesisStyle(BaseModel):
    paragraphs: list[ParagraphStyle] = Field(
        default_factory=list,
        description="文件中所有段落的讀取結果",
    )


# =============================================================================
# Core Functions
# =============================================================================


def read_thesis_style(
    file_path: str | Path,
    config: StyleReaderConfig | None = None,
) -> ThesisStyle:
    """Read entire PDF file and extract all paragraph information."""
    file_path = Path(file_path)
    config = config or StyleReaderConfig()

    if not file_path.exists():
        msg = f"PDF 檔案不存在: {file_path}"
        raise FileNotFoundError(msg)

    try:
        with pdfplumber.open(file_path) as pdf:
            all_paragraphs = [
                para
                for page_num, page in enumerate(pdf.pages, start=1)
                for para in read_page(page, page_num, config)
            ]
    except FileNotFoundError:
        raise
    except Exception as e:
        msg = f"無法讀取 PDF 檔案 {file_path}: {e}"
        raise ValueError(msg) from e

    return ThesisStyle(paragraphs=all_paragraphs)


def read_page(
    page: Page | None,
    page_number: int,
    config: StyleReaderConfig,
) -> list[ParagraphStyle]:
    """Read a single page and extract all paragraphs."""
    if not page:
        return []

    deduped_page = page.dedupe_chars(
        tolerance=DEDUPE_TOLERANCE,
        extra_attrs=["fontname", "size"],
    )

    words = deduped_page.extract_words(
        x_tolerance=config.x_tolerance,
        y_tolerance=config.y_tolerance,
        extra_attrs=["fontname", "size"],
        return_chars=True,
        keep_blank_chars=False,
    )

    if not words:
        return []

    lines = group_words_into_lines(words, config.y_tolerance)
    if not lines:
        return []

    paragraphs = detect_paragraphs(lines, config.paragraph_spacing_factor)
    for para in paragraphs:
        para.page_number = page_number

    return paragraphs


# =============================================================================
# Line Processing Functions
# =============================================================================


def group_words_into_lines(
    words: Sequence[dict[str, Any]],
    y_tolerance: float,
) -> list[list[dict[str, Any]]]:
    """將字詞依照垂直位置分組為行"""
    if not words:
        return []

    sorted_words = sorted(words, key=lambda w: (w["top"], w["x0"]))
    lines: list[list[dict[str, Any]]] = []
    current_line: list[dict[str, Any]] = [sorted_words[0]]

    for word in sorted_words[1:]:
        if abs(word["top"] - current_line[-1]["top"]) <= y_tolerance:
            current_line.append(word)
        else:
            lines.append(current_line)
            current_line = [word]

    if current_line:
        lines.append(current_line)

    return lines


def calculate_average_line_height(lines: list[list[dict[str, Any]]]) -> float:
    """計算平均行高"""
    if not lines:
        return DEFAULT_LINE_HEIGHT

    line_heights = [
        max(w.get("bottom", 0.0) for w in line) - min(w.get("top", 0.0) for w in line)
        for line in lines
        if line
    ]
    valid_heights = [h for h in line_heights if h > 0]

    return statistics.mean(valid_heights) if valid_heights else DEFAULT_LINE_HEIGHT


def calculate_line_spacing(
    prev_line: list[dict[str, Any]],
    current_line: list[dict[str, Any]],
) -> float:
    """計算兩行之間的垂直間距"""
    if not prev_line or not current_line:
        return 0.0

    prev_bottom: float = max(w.get("bottom", 0.0) for w in prev_line)
    current_top: float = min(w.get("top", 0.0) for w in current_line)

    return float(max(0.0, current_top - prev_bottom))


# =============================================================================
# Paragraph Detection Functions
# =============================================================================


def detect_paragraphs(
    lines: list[list[dict[str, Any]]],
    paragraph_spacing_factor: float,
) -> list[ParagraphStyle]:
    """Detect paragraph boundaries and group consecutive lines into paragraphs."""
    if not lines:
        return []

    avg_line_height = calculate_average_line_height(lines)
    paragraphs: list[ParagraphStyle] = []
    current_para_lines: list[list[dict[str, Any]]] = [lines[0]]

    for prev_line, current_line in pairwise(lines):
        line_spacing = calculate_line_spacing(prev_line, current_line)

        if is_new_paragraph(
            prev_line,
            current_line,
            line_spacing,
            avg_line_height,
            paragraph_spacing_factor,
        ):
            paragraphs.append(create_paragraph(current_para_lines))
            current_para_lines = [current_line]
        else:
            current_para_lines.append(current_line)

    if current_para_lines:
        paragraphs.append(create_paragraph(current_para_lines))

    return paragraphs


def is_new_paragraph(
    prev_line: list[dict[str, Any]],
    current_line: list[dict[str, Any]],
    line_spacing: float,
    avg_line_height: float,
    paragraph_spacing_factor: float,
) -> bool:
    """判斷當前行是否為新段落的開始"""
    return (
        has_large_spacing(line_spacing, avg_line_height, paragraph_spacing_factor)
        or has_indentation_change(prev_line, current_line)
        or has_font_size_change(prev_line, current_line)
    )


def create_paragraph(para_lines: list[list[dict[str, Any]]]) -> ParagraphStyle:
    """從行列表建立段落資訊物件"""
    text_parts: list[str] = []
    font_keys: set[str] = set()

    for line in para_lines:
        for word in line:
            text_parts.append(word["text"])
            font_keys.update(extract_font_keys(word))

    return ParagraphStyle(
        text=" ".join(text_parts),
        font_summary=sorted(font_keys),
        page_number=1,
    )


def extract_font_keys(word: dict[str, Any]) -> set[str]:
    """從字詞中提取字體資訊"""
    if not (chars := word.get("chars")):
        return set()

    return {
        f"{char.get('fontname', 'Unknown')} ({round(char.get('size', 0.0))}pt)"
        for char in chars
    }


# =============================================================================
# Paragraph Boundary Detection Functions
# =============================================================================


def has_large_spacing(
    line_spacing: float,
    avg_line_height: float,
    paragraph_spacing_factor: float,
) -> bool:
    """判斷行間距是否明顯增大"""
    return line_spacing > avg_line_height * paragraph_spacing_factor


def has_indentation_change(
    prev_line: list[dict[str, Any]],
    current_line: list[dict[str, Any]],
) -> bool:
    """判斷是否存在縮排變化"""
    if not prev_line or not current_line:
        return False

    prev_x0: float = min(w.get("x0", 0.0) for w in prev_line)
    current_x0: float = min(w.get("x0", 0.0) for w in current_line)

    return bool(abs(current_x0 - prev_x0) > INDENTATION_TOLERANCE)


def has_font_size_change(
    prev_line: list[dict[str, Any]],
    current_line: list[dict[str, Any]],
) -> bool:
    """判斷是否存在字體大小變化"""
    if not prev_line or not current_line:
        return False

    prev_sizes = {w.get("size", 0.0) for w in prev_line if w.get("size")}
    current_sizes = {w.get("size", 0.0) for w in current_line if w.get("size")}

    if not prev_sizes or not current_sizes:
        return False

    prev_avg = statistics.mean(prev_sizes)
    current_avg = statistics.mean(current_sizes)

    return bool(abs(current_avg - prev_avg) > FONT_SIZE_CHANGE_THRESHOLD)


# =============================================================================
# Tool Functions
# =============================================================================


def get_thesis_pdf_path(thesis: ThesisResponse) -> str:
    if thesis.pdf_path is None:
        msg = "Without a PDF of the thesis."
        raise ValueError(msg)

    pdf_path = thesis.absolute_pdf_path
    if not pdf_path or not Path(pdf_path).exists():
        msg = "Cannot find the PDF of the thesis."
        raise FileNotFoundError(msg)

    return pdf_path


@tool(description=READ_THESIS_STYLE_DESC)
async def read_thesis_style_tool(
    runtime: ToolRuntime[AgentContext],
) -> ThesisStyle | str:
    try:
        pdf_path = get_thesis_pdf_path(runtime.context.thesis)

        return await asyncio.to_thread(read_thesis_style, pdf_path)
    except Exception as e:
        return f"Failed to read thesis style: {e!s}"
