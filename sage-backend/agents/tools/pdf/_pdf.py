from pathlib import Path

from langchain.tools import ToolRuntime

from agents.common.context import AgentContext
from agents.common.thesis_store import get_thesis_from_runtime
from schemas.thesis.thesis import ThesisResponse

# pymupdf marks text content with type 0, in both get_text("dict") blocks
# and get_text("blocks") tuples.
TEXT_BLOCK_TYPE = 0


def compress_page_ranges(pages: list[int], max_segments: int | None = None) -> str:
    """Render sorted page numbers as compact ranges, e.g. 'p1-5, p7, p9-12'."""
    segments: list[str] = []
    start = prev = pages[0]
    for page in pages[1:]:
        if page == prev + 1:
            prev = page
            continue
        segments.append(f"p{start}" if start == prev else f"p{start}-{prev}")
        start = prev = page
    segments.append(f"p{start}" if start == prev else f"p{start}-{prev}")

    if max_segments is not None and len(segments) > max_segments:
        hidden = len(segments) - max_segments
        segments = [*segments[:max_segments], f"+{hidden} more segment(s)"]
    return ", ".join(segments)


def get_thesis_pdf_path(thesis: ThesisResponse) -> str:
    if thesis.pdf_path is None:
        msg = "Without a PDF of the thesis."
        raise ValueError(msg)

    pdf_path = thesis.absolute_pdf_path
    if not pdf_path or not Path(pdf_path).exists():
        msg = "Cannot find the PDF of the thesis."
        raise FileNotFoundError(msg)

    return pdf_path


async def resolve_thesis_pdf_path(runtime: ToolRuntime[AgentContext]) -> str:
    return get_thesis_pdf_path(await get_thesis_from_runtime(runtime))
