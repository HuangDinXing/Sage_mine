import bisect
import re
from typing import Annotated, Any

from langchain_core.documents import Document
from langchain_core.tools import tool
from langgraph.prebuilt import InjectedState

from models.thesis.thesis import Thesis
from models.toc import TocItem
from repositories.thesis_repository import ThesisRepository


def _build_line_starts(content: str) -> list[int]:
    """Build a list of character positions where each line starts.

    This function pre-computes line boundaries for efficient line number lookup
    using binary search. It handles all line ending types consistently.

    Args:
        content: The full text content.

    Returns:
        List of character positions where each line starts (0-indexed positions).
        The first element is always 0 (start of content).
    """
    lines = content.splitlines()
    line_starts = [0]
    pos = 0
    for line in lines:
        pos += len(line) + 1  # +1 for newline character
        line_starts.append(pos)
    return line_starts


def _get_line_number(line_starts: list[int], char_pos: int) -> int:
    """Get 1-based line number for a character position using binary search.

    Args:
        line_starts: Pre-computed list of line start positions.
        char_pos: Character position (0-based) in the content.

    Returns:
        The 1-based line number.
    """
    return bisect.bisect_right(line_starts, char_pos)


@tool(parse_docstring=True)
async def thesis_retrieval_tool(
    queries: list[str],
    state: Annotated[dict[str, Any], InjectedState],
    k: int = 4,
) -> list[Document]:
    """根據語義檢索論文相關內容的工具。

    使用時機:
        - 搜尋論文中特定章節、段落或特定主題相關內容
        - 尋找與特定關鍵詞或主題相關的章節段落。

    使用範例:
        - 要搜尋與「問題定義」相關的內容, 可以傳入關鍵詞列表: `["緒論", "問題定義"]`
        - 要搜尋與「實驗」相關的內容, 可以傳入關鍵詞列表: `["實驗"]`

    Args:
        queries (list[str]): 檢索的查詢內容, 如果有多個keywords, 請個別傳入每個keyword到列表中。
        state (dict): 注入的狀態物件, 包含論文和其他上下文資訊。
        k: 每個查詢返回的相關片段數量。預設為 4。

    Returns:
        list[Document]: 論文相關內容片段列表, 每個片段包含原始文字和元數據。Document會是以章節為單位的內容。
    """
    from containers import ApplicationContainer  # noqa: PLC0415

    container = ApplicationContainer()
    thesis_vector = container.thesis_vector()

    return await thesis_vector.search(
        queries=queries,
        thesis_id=state.get("thesis_id"),
        k=k,
    )


@tool(parse_docstring=True)
async def thesis_line_context_tool(
    line_number: int,
    state: Annotated[dict[str, Any], InjectedState],
    context_lines: int = 0,
) -> dict:
    """根據行號取得論文內容, 並可指定上下 n 行作為 context。

    使用時機:
        - 當你需要查看論文中特定行號附近的內容時使用。
        - 幫助理解特定行號在全文中的上下文。

    Args:
        line_number (int): 目標行號 (1-based)。
        state (dict): 注入的狀態物件, 包含論文和其他上下文資訊。
        context_lines (int): 上下文行數, 會額外包含上下各 n 行。

    Returns:
        dict: {
            'lines': list[str],  # 取得的內容行
            'start_line': int,   # 回傳內容的起始行號 (1-based)
            'end_line': int      # 回傳內容的結束行號 (1-based)
        }
    """
    from containers import ApplicationContainer

    container = ApplicationContainer()
    database = container.database()
    async for session in database.get_session():
        repo = ThesisRepository(session)
        thesis = await repo.get_by_id(state.get("thesis_id"))

        if thesis is None:
            msg = f"Thesis with id {state.get('thesis_id')} not found"
            raise ValueError(msg)

        thesis = Thesis.model_validate(thesis)
        lines = thesis.content.splitlines()
        total_lines = len(lines)
        idx = max(0, line_number - 1)
        start = max(0, idx - context_lines)
        end = min(total_lines, idx + context_lines + 1)

        return {
            "lines": lines[start:end],
            "start_line": start + 1,
            "end_line": end,
        }

    msg = "Can't retrieve thesis content"
    raise RuntimeError(msg)


@tool(parse_docstring=True)
async def thesis_image_search_tool(
    state: Annotated[dict[str, Any], InjectedState],
) -> list[dict]:
    """搜尋論文中所有圖片的工具。

    使用時機:
        - 當你需要取得論文中所有圖片的清單時使用。
        - 需要檢查圖片的標題、路徑或位置時使用。

    使用範例:
        - 取得論文中所有圖片資訊, 直接呼叫此工具即可。

    Args:
        state (dict): 注入的狀態物件, 包含論文和其他上下文資訊。

    Returns:
        list[dict]: 每個圖片的資訊, list 內每個 dict 包含:
            - title (str): 圖片標題 (即 alt text), 若無標題則為空字串。
            - image_path (str): 圖片路徑。
            - line_number (int): 圖片所在的行號 (1-based)。
        若論文中無圖片則回傳空 list。
    """
    from containers import ApplicationContainer

    container = ApplicationContainer()
    database = container.database()
    async for session in database.get_session():
        repo = ThesisRepository(session)
        thesis = await repo.get_by_id(state.get("thesis_id"))

        if thesis is None:
            msg = f"Thesis with id {state.get('thesis_id')} not found"
            raise ValueError(msg)

        thesis = Thesis.model_validate(thesis)

        pattern = r"!\[(.*?)\]\((.*?)\)"
        matches = list(re.finditer(pattern, thesis.content))

        # Pre-compute line boundaries for efficient line number lookup
        line_starts = _build_line_starts(thesis.content)

        return [
            {
                "title": match.group(1),
                "image_path": match.group(2),
                "line_number": _get_line_number(line_starts, match.start()),
            }
            for match in matches
        ]

    msg = "Can't retrieve thesis content"
    raise RuntimeError(msg)


@tool(parse_docstring=True)
async def thesis_formula_search_tool(
    state: Annotated[dict[str, Any], InjectedState],
) -> list[dict]:
    """搜尋論文中所有數學公式的工具。注意，不一定能搜尋完整。

    使用時機:
        - 當你需要取得論文中所有數學公式的清單時使用。
        - 需要檢查公式內容或位置時使用。

    使用範例:
        - 取得論文中所有數學公式資訊, 直接呼叫此工具即可。

    Args:
        state (dict): 注入的狀態物件, 包含論文和其他上下文資訊。

    Returns:
        list[dict]: 每個公式的資訊, list 內每個 dict 包含:
            - formula (str): 公式內容 (不包含 $$ 符號)。
            - line_number (int): 公式起始位置的行號 (1-based)。
        若論文中無公式則回傳空 list。
    """
    from containers import ApplicationContainer

    container = ApplicationContainer()
    database = container.database()
    async for session in database.get_session():
        repo = ThesisRepository(session)
        thesis = await repo.get_by_id(state.get("thesis_id"))

        if thesis is None:
            msg = f"Thesis with id {state.get('thesis_id')} not found"
            raise ValueError(msg)

        thesis = Thesis.model_validate(thesis)

        pattern = r"\$\$(.*?)\$\$"
        matches = list(re.finditer(pattern, thesis.content, re.DOTALL))

        # Pre-compute line boundaries for efficient line number lookup
        line_starts = _build_line_starts(thesis.content)

        return [
            {
                "formula": match.group(1).strip(),
                "line_number": _get_line_number(line_starts, match.start()),
            }
            for match in matches
        ]

    msg = "Can't retrieve thesis content"
    raise RuntimeError(msg)


@tool(parse_docstring=True)
async def thesis_toc_tool(
    state: Annotated[dict[str, Any], InjectedState],
) -> list[TocItem]:
    """取得論文的目錄 (Table of Contents), 提取所有標題及其層級與行號。

    使用時機:
        - 當你需要查看論文的整體結構和章節組織時使用。
        - 需要了解論文有哪些主要章節和子章節時使用。
        - 要定位特定章節的位置 (行號) 時使用。

    使用範例:
        - 取得論文的完整目錄結構, 直接呼叫此工具即可。

    Args:
        state (dict): 注入的狀態物件, 包含論文和其他上下文資訊。

    Returns:
        list[TocItem]: 目錄項目列表, 每個項目包含:
            - level (int): 標題層級 (1-6), 1 為最高層級 (例如 Markdown 中的 #)。
            - text (str): 標題文字內容。
            - line_number (int): 標題所在的行號 (1-based)。
        若論文中無標題則回傳空 list。
    """
    from containers import ApplicationContainer

    container = ApplicationContainer()
    toc_extractor = container.toc_extractor()
    database = container.database()

    async for session in database.get_session():
        repo = ThesisRepository(session)
        thesis = await repo.get_by_id(state.get("thesis_id"))

        if thesis is None:
            msg = f"Thesis with id {state.get('thesis_id')} not found"
            raise ValueError(msg)

        thesis = Thesis.model_validate(thesis)

        return toc_extractor.extract_toc(thesis)

    msg = "Can't retrieve thesis content"
    raise RuntimeError(msg)
