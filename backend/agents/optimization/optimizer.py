"""Thesis content optimization module.

This module provides the Optimizer class which analyzes thesis content
and generates comprehensive optimization recommendations following
academic writing best practices and guidelines.
"""

from langchain.prompts import ChatPromptTemplate
from langchain_core.output_parsers.string import StrOutputParser
from langchain_google_genai import ChatGoogleGenerativeAI

from models.thesis import Thesis as PydanticThesis
from services.base_service import BaseService

OPTIMIZE_RULES_PATH = "/app/agents/optimization/prompts/optimize-guide.md"


HUMAN_PROMPT_TEMPLATE = """請根據系統提示中定義的角色與指南，對「待優化的論文內容」進行分析，並嚴格遵循「輸出格式要求」來產生一份完整的「論文優化分析報告」。

<output_instructions>
## 思考鏈 (Chain of Thought)
在產生最終報告前，請先在腦中一步步思考：
1.  **閱讀與理解**：我已經仔細閱讀了「論文優化指南」和「待優化的論文內容」。
2.  **逐章分析**：我會從緒論開始，一章一章地將論文內容與指南中的規則進行比對。
3.  **記錄問題**：對於每個章節，我會記下所有不符合規則的地方。
4.  **草擬建議**：針對每個問題，我會構思具體的修改建議，並使用 `diff` 格式來呈現。
5.  **格式化報告**：我會將所有分析和建議整理成指定的 Markdown 格式。如果沒有發現任何問題，我就會輸出預設的無問題回覆。
6.  **最終審查**：在輸出前，我會再次檢查報告的格式是否完全符合要求，確保沒有遺漏。

---

## 輸出格式規則
請嚴格遵循以下格式，僅針對需要改進的部分產生一份 Markdown 格式的分析報告。

```markdown
# 論文優化分析報告

## 章節分析與改進建議

### 1. [章節名稱，例如：緒論]

**問題分析：**
[此處清晰地說明該章節在哪個部分不符合「論文優化指南」中的哪一條規則。]

**修改建議：**
[針對上述問題，提供具體的文字修改建議。請將建議修改的內容放入 Markdown 的 diff 語法塊中。]

---

### 2. [下一個需要改進的章節名稱]
...
```

### 修改建議的格式規則

1. 取代 (Replace)
說明: 當需要修改某段文字時使用。
格式: 在 diff 區塊中，必須包含前一行和後一行作為上下文，且這些上下文行不加任何 + 或 - 前綴。
範例:

```diff
  這是被修改文字的上一行原文。
- 這是需要被取代的舊文字。
+ 這是取代後的新文字。
  這是被修改文字的下一行原文。
```

2. 刪除 (Delete)
說明: 當需要刪除某段文字時使用。
格式: 在 diff 區塊中，必須包含前一行和後一行作為上下文，且這些上下文行不加任何 + 或 - 前綴。
範例:

```diff
  這是被刪除文字的上一行原文。
- 這是一段應該被刪除的文字。
  這是被刪除文字的下一行原文。
```

3. 新增 (Add)
說明: 當需要在原文中插入新內容時使用。
格式: 在 diff 區塊中，必須包含前一行和後一行作為上下文，且這些上下文行不加任何 + 或 - 前綴。
範例:

```diff
  這是新增文字的上一行原文。
+ 這是建議新增的文字。
+ 新增內容可以是多行。
  這是被新增文字的下一行原文。
```

---

## 無問題時的輸出範例
如果經過分析後，你認為論文內容完全符合所有優化指南，沒有任何需要修改的地方，請**僅**回覆以下這句話，不要有任何其他多餘的文字：

`您的論文內容基本符合優化指南，沒有發現需要修改的地方。`
</output_instructions>

---

<thesis_to_analyze>
### 論文標題：{title}
### 關鍵字：{keywords}

{content}
</thesis_to_analyze>
"""


class Optimizer(BaseService):
    """Thesis content optimizer for academic writing improvement.

    This class analyzes thesis content against academic writing guidelines
    and generates comprehensive optimization recommendations. It uses
    LLM-powered analysis to identify areas for improvement and provide
    specific suggestions with diff-style formatting.

    The optimizer follows a structured approach to analyze thesis content
    according to predefined optimization rules and generates detailed
    reports with actionable improvement suggestions.

    Attributes:
        __optimizer: LangChain pipeline for optimization analysis.
    """

    def __init__(self) -> None:
        """Initialize the Optimizer with LLM and optimization rules.

        Sets up the LangChain pipeline with Google Generative AI model
        and loads optimization rules from the guidelines file.

        Raises:
            Exception: If LLM initialization or rules loading fails.
        """
        super().__init__()

        self.logger.info(
            "Initializing Optimizer with LLM model: %s", self.config.LLM_MODEL,
        )

        try:
            llm = ChatGoogleGenerativeAI(
                temperature=0,
                model=self.config.LLM_MODEL,
                api_key=self.config.API_KEY,
            )

            self.logger.debug(
                "Loading optimization rules from: %s", OPTIMIZE_RULES_PATH,
            )

            prompt_chain = ChatPromptTemplate.from_messages(
                [
                    ("system", self.__load_optimization_rules()),
                    ("human", HUMAN_PROMPT_TEMPLATE),
                ],
            )

            self.__optimizer = prompt_chain | llm | StrOutputParser()

            self.logger.info("Optimizer initialized successfully")

        except Exception as e:
            self.logger.error(
                "Failed to initialize Optimizer: %s", str(e), exc_info=True,
            )
            raise

    def __load_optimization_rules(self) -> str:
        """Load optimization rules from markdown file.

        Attempts to read the optimization guidelines from the specified
        markdown file. Falls back to default guidelines if file is not found.

        Returns:
            str: Optimization rules content or fallback message.
        """
        try:
            self.logger.debug(
                "Loading optimization rules from file: %s", OPTIMIZE_RULES_PATH,
            )

            with open(OPTIMIZE_RULES_PATH, encoding="utf-8") as file:
                rules_content = file.read()

            if not rules_content or not rules_content.strip():
                self.logger.warning(
                    "Optimization rules file is empty: %s", OPTIMIZE_RULES_PATH,
                )
                return "使用一般的學術寫作優化原則。"

            self.logger.info(
                "Successfully loaded optimization rules, content length: %d",
                len(rules_content),
            )

            return rules_content

        except FileNotFoundError:
            self.logger.warning(
                "Optimization rules file not found at: %s", OPTIMIZE_RULES_PATH,
            )
            return "使用一般的學術寫作優化原則。"
        except OSError as e:
            self.logger.exception("IO error reading optimization rules file: %s", str(e))
            return "使用一般的學術寫作優化原則。"
        except Exception as e:
            self.logger.exception("Unexpected error loading optimization rules: %s", str(e))
            return "使用一般的學術寫作優化原則。"

    async def ainvoke(self, thesis: PydanticThesis) -> str:
        """Analyze thesis content and generate optimization recommendations.

        Processes the thesis content against optimization guidelines and
        generates a comprehensive analysis report with specific improvement
        suggestions formatted as diff blocks.

        Args:
            thesis (PydanticThesis): The thesis document to analyze.

        Returns:
            str: Detailed optimization analysis report with recommendations.

        Raises:
            Exception: If thesis analysis fails.
        """
        thesis_info = f"ID: {getattr(thesis, 'id', 'unknown')}, Title: '{getattr(thesis, 'title', 'unknown')}'"

        self.logger.info(
            "Starting thesis optimization analysis for thesis - %s", thesis_info,
        )

        try:
            # Validate thesis input
            if not thesis:
                msg = "論文物件為空，無法進行優化分析"
                raise ValueError(msg)

            # Prepare thesis data for analysis
            thesis_data = {
                "title": getattr(thesis, "title", "未提供標題"),
                "keywords": self.__format_keywords(thesis),
                "content": getattr(thesis, "content", ""),
            }

            # Validate content
            if not thesis_data["content"] or not thesis_data["content"].strip():
                msg = "論文內容為空，無法進行優化分析"
                raise ValueError(msg)

            self.logger.debug(
                "Thesis data prepared - Title: '%s', Keywords: '%s', Content length: %d",
                thesis_data["title"],
                thesis_data["keywords"],
                len(thesis_data["content"]),
            )

            # Invoke optimization analysis
            result = await self.__optimizer.ainvoke(thesis_data)

            if not result or not isinstance(result, str):
                msg = "優化分析返回無效結果"
                raise ValueError(msg)

            self.logger.info(
                "Thesis optimization analysis completed successfully for thesis - %s, result length: %d",
                thesis_info,
                len(result),
            )

            return result

        except Exception as e:
            error_msg = f"論文優化分析失敗 - {thesis_info}: {e!s}"
            self.logger.error(
                "Thesis optimization failed for %s: %s",
                thesis_info,
                str(e),
                exc_info=True,
            )
            raise Exception(error_msg)

    def __format_keywords(self, thesis: PydanticThesis) -> str:
        """Format thesis keywords for analysis.

        Extracts and formats keywords from the thesis object into a
        comma-separated string for analysis.

        Args:
            thesis (PydanticThesis): The thesis object containing keywords.

        Returns:
            str: Formatted keywords string or fallback message.
        """
        try:
            keywords = getattr(thesis, "keywords", None)

            if not keywords:
                return "無關鍵字"

            if hasattr(keywords, "__iter__") and not isinstance(keywords, str):
                # Handle list of keyword objects
                keyword_names = [
                    getattr(keyword, "name", str(keyword))
                    for keyword in keywords
                    if keyword
                ]
                return ", ".join(keyword_names) if keyword_names else "無關鍵字"
            # Handle single keyword or string
            return str(keywords) if keywords else "無關鍵字"

        except Exception as e:
            self.logger.warning("Error formatting keywords: %s", str(e))
            return "無關鍵字"
            return "無關鍵字"
