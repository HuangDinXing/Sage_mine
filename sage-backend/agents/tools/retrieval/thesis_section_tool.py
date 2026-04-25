from langchain.tools import ToolRuntime, tool
from pydantic import BaseModel, Field

from agents.common.context import AgentContext
from agents.common.thesis_store import get_thesis
from agents.tools.retrieval.thesis_toc_tool import TocItem, extract_toc

READ_SECTION_DESC = """\
Reads a thesis section by heading text (case-insensitive exact match).

Prefer the deepest matching heading: pass "3.2.1 Data Preprocessing" rather than "Chapter 3 Methodology". Duplicate headings across chapters all come back as separate entries. Non-leaf sections over 30 lines return an error naming the subsections to read instead.\
"""

MAX_NON_LEAF_LINES = 30


class SectionContent(BaseModel):
    heading: str
    start_line: int
    content: str


class ReadSectionArgs(BaseModel):
    heading: str = Field(..., description="The heading text of the section to read")


class ReadSectionResult(BaseModel):
    sections: list[SectionContent] = Field(default_factory=list)
    error: str | None = None


def _find_matches(
    toc: list[TocItem],
    heading: str,
) -> list[tuple[int, TocItem]]:
    target = heading.strip().casefold()
    return [
        (i, item)
        for i, item in enumerate(toc)
        if item.text.strip().casefold() == target
    ]


def _section_end_line(
    toc: list[TocItem],
    idx: int,
    total_lines: int,
) -> int:
    target_level = toc[idx].level
    for j in range(idx + 1, len(toc)):
        if toc[j].level <= target_level:
            return toc[j].line_number - 1
    return total_lines


def _is_leaf(toc: list[TocItem], idx: int) -> bool:
    if idx == len(toc) - 1:
        return True
    return toc[idx + 1].level <= toc[idx].level


def _direct_subsections(toc: list[TocItem], idx: int) -> list[str]:
    parent_level = toc[idx].level
    child_level = parent_level + 1
    subs: list[str] = []
    for j in range(idx + 1, len(toc)):
        if toc[j].level <= parent_level:
            break
        if toc[j].level == child_level:
            subs.append(toc[j].text)
    return subs


@tool(description=READ_SECTION_DESC, args_schema=ReadSectionArgs)
async def read_section(
    heading: str,
    runtime: ToolRuntime[AgentContext],
) -> ReadSectionResult:
    assert runtime.store is not None
    thesis = await get_thesis(runtime.store, runtime.context.thesis_id)
    content = thesis.content or ""
    lines = content.splitlines()
    total_lines = len(lines)
    toc = extract_toc(thesis)

    matches = _find_matches(toc, heading)
    if not matches:
        return ReadSectionResult(
            error=(
                f"Section '{heading}' does not exist in the thesis "
                "(matched against the complete heading enumeration)."
            ),
        )

    sections: list[SectionContent] = []
    errors: list[str] = []

    for idx, item in matches:
        end_line = _section_end_line(toc, idx, total_lines)
        start_line = item.line_number
        line_count = end_line - start_line + 1
        is_leaf = _is_leaf(toc, idx)

        if not is_leaf and line_count > MAX_NON_LEAF_LINES:
            subs = _direct_subsections(toc, idx)
            errors.append(
                f"Section '{item.text}' too large ({line_count} lines). "
                f"Read one of: {subs}",
            )
            continue

        section_text = "\n".join(lines[start_line - 1 : end_line])
        sections.append(
            SectionContent(
                heading=item.text,
                start_line=start_line,
                content=section_text,
            ),
        )

    error_msg = "\n\n".join(errors) if errors else None
    return ReadSectionResult(sections=sections, error=error_msg)
