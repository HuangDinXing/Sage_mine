"""Modification analyzer module for converting diff-based reports to structured operations.

This module provides the ModificationAnalyzer class which processes analysis reports
containing Markdown diff blocks and converts them into structured JSON operations
that can be applied to thesis content.
"""

import re
from typing import Any

from langchain.prompts import ChatPromptTemplate
from langchain_core.runnables.config import RunnableConfig
from langchain_google_genai import ChatGoogleGenerativeAI
from pydantic import BaseModel, Field

from services.base_service import BaseService


class ContentModification(BaseModel):
    """Represents a single operation to modify the thesis content.

    This class defines the structure for content modification operations
    that can be applied to thesis documents, supporting add, replace,
    and delete operations.

    Attributes:
        op (str): Operation type - must be 'add', 'replace', or 'delete'.
        context (str | None): For 'add' operations, the original text before
            insertion point for positioning. Null for other operations.
        old (str | None): Original text to be replaced or deleted.
            Null for 'add' operations.
        new (str | None): New text to add or replace with.
            Null for 'delete' operations.
    """

    op: str = Field(
        description="操作類型，必須是 'add'（新增）、'replace'（取代）或 'delete'（刪除）中的一個。",
    )
    context: str | None = Field(
        default=None,
        description="對於 'add' 操作，這是新文本插入位置之前的那段原文，用於定位。對於其他操作，此欄位為 null。",
    )
    old: str | None = Field(
        default=None,
        description="要被取代或刪除的原始文本。對於 'add' 操作，此欄位應為 null。",
    )
    new: str | None = Field(
        default=None,
        description="要新增或用於取代的文本。對於 'delete' 操作，此欄位應為 null。",
    )


class ContentModifications(BaseModel):
    """A collection of operations to apply to the thesis content.

    This class represents a list of ContentModification operations
    that should be applied to modify thesis content, with utilities
    for JSON-RPC transmission.

    Attributes:
        operations (List[ContentModification]): List of modification operations
            derived from diff analysis.
    """

    operations: list[ContentModification] = Field(
        default_factory=list,
        description="從 diff 分析出的操作指令列表。",
    )

    def to_dict_list(self) -> list[dict[str, Any]]:
        """Convert ContentModifications to a list of dictionaries for JSON-RPC transmission.

        Returns:
            List[dict[str, Any]]: List of operation dictionaries suitable for
                JSON serialization and transmission via JSON-RPC.
        """
        return [operation.model_dump() for operation in self.operations]


# --- Prompts ---
SYSTEM_PROMPT_TEMPLATE = """# 角色：Markdown Diff 結構化指令生成器

你的核心任務是將一份包含 Markdown `diff` 格式修改建議的分析報告，轉換成一個結構化的 JSON 物件列表。每個物件代表一個具體的修改操作：新增（add）、取代（replace）或刪除（delete）。

<instructions>
## 核心指令
1.  仔細閱讀使用者提供的「分析報告」。
2.  找出報告中所有使用 `diff` 語法（以 ```diff 開頭）標記的區塊。
3.  對於每一個 `diff` 區塊，分析其內容和上下文，判斷是屬於「新增」、「取代」還是「刪除」操作。
4.  根據分析結果，生成一個對應的 `ContentModification` JSON 物件。
5.  將所有生成的 `ContentModification` 物件彙整成一個名為 `operations` 的 JSON 列表。

## `diff` 區塊分析規則
-   **新增 (add)**: `diff` 區塊中只有出現以 `+` 開頭的行。
-   **刪除 (delete)**: `diff` 區塊中只有出現以 `-` 開頭的行。
-   **取代 (replace)**: `diff` 區塊中同時出現以 `-` 和 `+` 開頭的行。

## `ContentModification` 物件生成規則

### 1. 新增 (add)
如果 `diff` 區塊中只有出現以 `+` 開頭的行：
- `op`: "add"
- `context`: 從 `diff` 區塊裡尋找新增文字的前一行原文作為上下文。
- `old`: null
- `new`: 將所有 `+` 行的內容合併成一個字串。

**範例**:
- **輸入 `diff`**:
  ```diff
  本研究旨在...
  + 這是一段被新增的文字。
  ```

- **輸出 JSON 物件**:
  ```json
  {{
    "op": "add",
    "context": "本研究旨在...",
    "old": null,
    "new": "這是一段被新增的文字。"
  }}
  ```

### 2. 刪除 (delete)
如果 `diff` 區塊中只有出現以 `-` 開頭的行：
- `op`: "delete"
- `context`: null
- `old`: 將所有 `-` 行的內容合併成一個字串。
- `new`: null

**範例**:
- **輸入 `diff`**:
  ```diff
  - 這是一段被刪除的文字。
  ```
- **輸出 JSON 物件**:
  ```json
  {{
    "op": "delete",
    "context": null,
    "old": "這是一段被刪除的文字。",
    "new": null
  }}
  ```

### 3. 取代 (replace)
如果 `diff` 區塊中同時出現以 `-` 和 `+` 開頭的行：
- `op`: "replace"
- `context`: null
- `old`: 將所有 `-` 行的內容合併成一個字串。
- `new`: 將所有 `+` 行的內容合併成一個字串。

**範例**:
- **輸入 `diff`**:
  ```diff
  - 舊的文字。
  + 新的文字。
  ```
- **輸出 JSON 物件**:
  ```json
  {{
    "op": "replace",
    "context": null,
    "old": "舊的文字。",
    "new": "新的文字。"
  }}
  ```

## 邊界情況處理
-   如果報告中不包含任何 `diff` 區塊，請返回一個空的 `operations` 列表：`{{"operations": []}}`。
-   在合併多行文字時，請使用 `\\n` 作為換行符。
</instructions>

<output_format>
請嚴格按照 `ContentModifications` 的 Pydantic 模型輸出 JSON 格式。
</output_format>
"""

HUMAN_PROMPT_TEMPLATE = """請根據以下分析報告內容，生成一個結構化的操作指令列表。

<analysis_report>
{content}
</analysis_report>
"""


class ModificationAnalyzer(BaseService):
    """Analyzes thesis optimization reports and generates structured modification operations.

    This class processes analysis reports containing Markdown diff blocks and converts
    them into structured ContentModifications that can be applied programmatically
    to modify thesis content. It uses LLM to parse diff blocks and generate
    appropriate operations.

    Attributes:
        __generator: LangChain pipeline for generating structured operations from text.
    """

    def __init__(self) -> None:
        """Initialize the ModificationAnalyzer with LLM and prompt chain.

        Sets up the LangChain pipeline with Google Generative AI model
        and structured output parsing for ContentModifications.
        """
        super().__init__()

        self.logger.info(
            "Initializing ModificationAnalyzer with LLM model: %s",
            self.config.LLM_MODEL,
        )

        try:
            llm = ChatGoogleGenerativeAI(
                temperature=0,
                model=self.config.LLM_MODEL,
                api_key=self.config.API_KEY,
            )

            structured_llm = llm.with_structured_output(ContentModifications)

            prompt_chain = ChatPromptTemplate.from_messages(
                [
                    ("system", SYSTEM_PROMPT_TEMPLATE),
                    ("human", HUMAN_PROMPT_TEMPLATE),
                ],
            )

            self.__generator = prompt_chain | structured_llm

            self.logger.info("ModificationAnalyzer initialized successfully")

        except Exception as e:
            self.logger.error(
                "Failed to initialize ModificationAnalyzer: %s", str(e), exc_info=True,
            )
            raise

    async def ainvoke(self, content: str) -> ContentModifications:
        """Analyze content and generate structured modification operations.

        Processes the input content to extract diff blocks and generates
        structured ContentModifications that can be applied to modify
        thesis content programmatically.

        Args:
            content (str): Analysis report content containing diff blocks.

        Returns:
            ContentModifications: Structured operations to apply to content.

        Raises:
            Exception: If content processing or LLM invocation fails.
        """
        self.logger.info(
            "Starting modification analysis for content length: %d",
            len(content) if content else 0,
        )

        try:
            # Extract and validate diff blocks
            extracted_content = self.__extract_diff_block(content)

            if not extracted_content:
                self.logger.info(
                    "No diff blocks found in content, returning empty operations",
                )
                return ContentModifications(operations=[])

            self.logger.debug(
                "Extracted diff content: %s",
                (
                    extracted_content[:200] + "..."
                    if len(extracted_content) > 200
                    else extracted_content
                ),
            )

            # Generate structured operations using LLM
            result = await self.__generator.ainvoke(
                {"content": extracted_content},
                config=RunnableConfig(
                    tags=["optimize", "generate_operation"],
                    metadata={
                        "content_length": len(extracted_content),
                        "content_preview": (
                            extracted_content[:200] + "..."
                            if len(extracted_content) > 200
                            else extracted_content
                        ),
                    },
                ),
            )

            self.logger.info(
                "Generated %d modification operations successfully",
                len(result.operations),
            )

            # Log operation types for debugging
            op_types = [op.op for op in result.operations]
            self.logger.debug("Operation types generated: %s", op_types)

            return result

        except Exception as e:
            self.logger.error(
                "Failed to analyze modifications for content: %s", str(e), exc_info=True,
            )
            # Return empty operations instead of raising to maintain service stability
            return ContentModifications(operations=[])

    def __extract_diff_block(self, content: str) -> str:
        """Extract diff blocks from markdown content.

        Searches for diff code blocks in the content and extracts their content
        for further processing. Handles multiple diff blocks by joining them.

        Args:
            content (str): Input content that may contain diff blocks.

        Returns:
            str: Extracted diff content, or empty string if no valid diff blocks found.
        """
        if not content or not isinstance(content, str):
            self.logger.warning(
                "Invalid content provided for diff extraction: %s",
                type(content).__name__,
            )
            return ""

        # Regular expression pattern to match diff blocks:
        # ```diff 開始標記（可能有額外的空白）
        # (.*?) 捕獲 diff 內容（非貪婪匹配）
        # ``` 結束標記
        # re.DOTALL 讓 . 匹配換行符
        pattern = r"```diff\s*\n(.*?)\n```"

        try:
            matches = re.findall(pattern, content, re.DOTALL | re.MULTILINE)

            self.logger.debug("Found %d diff blocks in content", len(matches))

            # Filter out empty diff blocks and strip whitespace
            non_empty_matches = [
                match.strip() for match in matches if match and match.strip()
            ]

            if not non_empty_matches:
                self.logger.info("No non-empty diff blocks found in content")
                return ""

            self.logger.debug(
                "Extracted %d non-empty diff blocks", len(non_empty_matches),
            )

            # Join multiple diff blocks with separator
            result = "\n\n---\n\n".join(non_empty_matches)

            self.logger.debug(
                "Combined diff blocks into content of length: %d", len(result),
            )

            return result

        except re.error as regex_error:
            self.logger.error(
                "Regex error during diff extraction: %s",
                str(regex_error),
                exc_info=True,
            )
            # Fallback: return original content if regex fails
            return content
        except Exception as e:
            self.logger.error(
                "Unexpected error during diff extraction: %s", str(e), exc_info=True,
            )
            # Fallback: return original content for any other errors
            return content
