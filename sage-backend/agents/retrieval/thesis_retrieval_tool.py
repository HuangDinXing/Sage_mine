from langchain.tools import ToolRuntime, tool
from langchain_core.documents import Document
from pydantic import BaseModel, Field

from agents.common.context import AgentContext

SEMANTIC_SEARCH_DESC = """\
Perform semantic search to find relevant passages in the thesis.

Use this tool when:
- Searching for content by meaning, not exact keywords
- Finding sections discussing a specific topic or concept
- Locating relevant context when you don't know the exact wording
- Answering questions about thesis content

Parameters:
- `queries` (required): List of search queries (can search multiple topics at once)
- `k` (optional, default=4): Number of results per query; increase for broader coverage

Returns a list of Document objects with:
- `page_content`: The matched text passage
- `metadata`: Source information (e.g., section, page)

Example: queries=['research methodology', 'data collection'], k=3
→ Returns up to 6 passages (3 per query) most relevant to these topics."""


class SemanticSearchArgs(BaseModel):
    queries: list[str] = Field(..., description="List of query strings to search for")
    k: int = Field(4, description="Number of results to return per query")


@tool(
    description=SEMANTIC_SEARCH_DESC,
    args_schema=SemanticSearchArgs,
)
async def semantic_search(
    queries: list[str],
    runtime: ToolRuntime[AgentContext],
    k: int = 4,
) -> list[Document] | str:
    from utils.thesis_vector import ThesisVector  # noqa: PLC0415

    if runtime.context.user_config.provider_config is None:
        return "ERROR [Configuration Error]: LLM provider not configured. Please set up your provider in settings."

    thesis_vector = ThesisVector(
        provider_config=runtime.context.user_config.provider_config,
    )

    return await thesis_vector.search(
        queries=queries,
        thesis_id=str(runtime.context.thesis.id),
        k=k,
    )
