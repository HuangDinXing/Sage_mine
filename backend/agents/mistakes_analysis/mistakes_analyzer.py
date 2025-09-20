#!/usr/bin/env python3

from pathlib import Path
from typing import cast

from langchain.prompts import ChatPromptTemplate
from pydantic import BaseModel, Field

from agents.common.models import AgentModel
from models.thesis import Thesis
from utils import logger

COMMON_MISTAKES_RULES_PATH = "/app/agents/mistakes_analysis/common-mistakes.md"


def load_common_mistakes_rules() -> str:
    with Path(COMMON_MISTAKES_RULES_PATH).open(encoding="utf-8") as file:
        rules_content = file.read()

        assert rules_content, "Common mistakes rules file is empty"
        assert rules_content.strip(), (
            "Common mistakes rules file contains only whitespace"
        )

        return rules_content


rules = load_common_mistakes_rules()

SYSTEM_PROMPT_TEMPLATE = f"""<role>你是一個論文錯誤檢測專家。</role>

<instructions>
- 請根據<thesis_common_mistakes_rules>, 對<thesis>進行分析, 你需要針對每一條規則進行檢查, 輸出每一條規則的分析結果。
- 請嚴格進行檢查, 只要有一點不符合規則, 就視為不符合, 並且給出具體的修改建議。
- 必須要跟<thesis_common_mistakes_rules>中的規則完全符合, 才視為符合規則。
</instructions>

<thesis_common_mistakes_rules>{rules}</thesis_common_mistakes_rules>
"""

HUMAN_PROMPT_TEMPLATE = """<thesis>
<title>{title}</title>

<keywords>{keywords}</keywords>

<content>{content}</content>
</thesis>
"""

ANALYSIS_REPORT_TEMPLATE = """- **錯誤類型:** {rule_type}

- **錯誤位置:** {location}

- **錯誤解釋:** {explanation}

- **修改建議:**
    - **修改前:**
    {original_content}
    - **修改後:**
    {modified_content}

---
"""


class ModificationSuggestion(BaseModel):
    """修改建議

    Attributes:
        original_content (str): 修改前的原始內容, **請輸出完整的句子或段落內容, 禁止省略上下文**
        modified_content (str): 修改後的內容, **請輸出完整的句子或段落內容, 禁止省略上下文**
    """

    original_content: str = Field(
        description="修改前的原始內容, **請輸出完整的句子或段落內容, 禁止省略上下文**",
    )
    modified_content: str = Field(
        description="修改後的內容, **請輸出完整的句子或段落內容, 禁止省略上下文**",
    )


class AnalysisResult(BaseModel):
    """分析結果

    Attributes:
        rule_type (str): 錯誤類型, 規則的名字或描述
        location (str): 錯誤位置, 指出具體的章節或段落位置
        explanation (str): 錯誤解釋, 詳細說明符合或者是不符合的原因
        modification_suggestion (ModificationSuggestion | None): 修改建議, 若符合規則則為 None, 否則提供修改建議
    """

    rule_type: str = Field(
        title="錯誤類型",
        description="規則的名字或描述",
    )
    location: str = Field(
        title="錯誤位置",
        description="指出具體的章節或段落位置",
    )
    explanation: str = Field(
        title="錯誤解釋",
        description="詳細說明符合或者是不符合的原因",
    )
    modification_suggestion: ModificationSuggestion | None = Field(
        title="修改建議",
        description="修改建議, 若符合規則則為 None, 否則提供修改建議",
    )


class AnalysisResults(BaseModel):
    """分析結果列表

    Attributes:
        analysis_results (list[AnalysisResult]): 分析結果列表
    """

    analysis_results: list[AnalysisResult] = Field(description="分析結果列表")


class MistakesAnalyzer:
    def __init__(self, model: AgentModel) -> None:
        prompt_chain = ChatPromptTemplate.from_messages(
            [
                ("system", SYSTEM_PROMPT_TEMPLATE),
                ("human", HUMAN_PROMPT_TEMPLATE),
            ],
        )

        structured_llm = model.with_structured_output(AnalysisResults)

        self.__analyzer = prompt_chain | structured_llm

    async def ainvoke(self, thesis: Thesis) -> str:
        try:
            logger.info(f"Starting analysis mistakes for thesis - {thesis.title}")

            raw_result = await self.__analyzer.ainvoke(
                {
                    "title": thesis.title,
                    "keywords": self.__format_keywords(thesis),
                    "content": thesis.content,
                },
            )

            if isinstance(raw_result, dict):
                result = AnalysisResults(**raw_result)
            else:
                result = cast("AnalysisResults", raw_result)

            report = self.__generate_report(result.analysis_results)
        except Exception as e:
            error_msg = (
                f"Failed analysis mistakes for thesis - {thesis.title}, error: {e!s}"
            )
            logger.error(
                error_msg,
                exc_info=True,
            )

            return error_msg
        else:
            logger.info(f"Completed analysis mistakes for thesis - {thesis.title}")
            return report

    def __format_keywords(self, thesis: Thesis) -> str:
        return (
            "、".join([k.name for k in thesis.keywords])
            if thesis.keywords
            else "無關鍵字"
        )

    def __generate_report(self, result: list[AnalysisResult]) -> str:
        errors = [r for r in result if r.modification_suggestion is not None]

        if not errors:
            return "在您的論文中沒有發現任何錯誤, 沒有需要修改的地方。"

        return "# 論文錯誤分析報告\n\n" + "\n\n".join(
            f"## 錯誤 {i + 1}\n\n"
            + ANALYSIS_REPORT_TEMPLATE.format(
                rule_type=error.rule_type,
                location=error.location,
                explanation=error.explanation,
                original_content="\n".join(
                    f"> {line}"
                    for line in error.modification_suggestion.original_content.split(
                        "\n",
                    )
                ),
                modified_content="\n".join(
                    f"> {line}"
                    for line in error.modification_suggestion.modified_content.split(
                        "\n",
                    )
                ),
            )
            for i, error in enumerate(errors)
            if error.modification_suggestion is not None
        )
