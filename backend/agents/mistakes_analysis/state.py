import operator
from typing import Annotated

from pydantic import BaseModel, Field
from typing_extensions import NotRequired, TypedDict


class Rule(BaseModel):
    """結構化規則模型

    Attributes:
        name (str): 規則名稱，從 <name> tag 提取
        description (str): 規則描述，從 <description> tag 提取
        additional (str): 除了 name 和 description 外的所有額外內容，
            包含 <wrong-example>、<correct-example>、<explanation>、<example> 等 tag
    """

    name: str = Field(
        title="規則名稱",
        description="從 <name> tag 提取的規則名稱",
    )
    description: str = Field(
        title="規則描述",
        description="從 <description> tag 提取的規則描述",
    )
    additional: str = Field(
        title="額外內容",
        description="除了 name 和 description 外的所有額外內容，包含各種範例和說明",
        default="",
    )


# TODO: 留著 response agent 會用到
class ModificationSuggestion(BaseModel):
    """結構化修改建議模型
    Attributes:
        original_content (str): 修正錯誤前的內容片段，前後文最多三行
        modified_content (str): 修正錯誤後的內容片段，前後文最多三行
    """

    original_content: str = Field(
        title="修正錯誤前的內容",
        description="論文中出現錯誤的內容片段，前後文最多三行。",
    )
    modified_content: str = Field(
        title="修正錯誤後的內容",
        description="論文中修正錯誤後的內容片段，前後文最多三行。",
    )


class ThesisMistake(BaseModel):
    """論文錯誤

    Attributes:
        rule_type (str): 規則的名字或描述，不得為空
        location (str): 錯誤位置對應的完整章節，不得為空
        explanation (str): 詳細說明不符合規則的原因，不得為空
        suggestion (str): 針對錯誤提供的修改建議，幫助作者理解如何改進論文內容。
    """

    rule_type: str = Field(
        title="錯誤類型",
        description="規則的名字或描述，不得為空。",
    )
    location: str = Field(
        title="錯誤位置",
        description="錯誤位置對應的完整章節，不得為空。",
    )
    explanation: str = Field(
        title="錯誤解釋",
        description="詳細說明不符合規則的原因，不得為空。",
    )
    suggestion: str = Field(
        title="修改建議",
        description="針對錯誤提供的修改建議，幫助作者理解如何改進論文內容。",
    )


class Step(BaseModel):
    description: str = Field(
        description="具體的任務描述。",
    )

    return_description: str = Field(
        description="預期的回傳資訊描述, 說明收集到的資訊應該包含哪些內容。蒐集的資訊需確保有上下文，幫助產生詳細的論文修改建議。",
    )


class MistakesAnalysisState(TypedDict):
    """Mistakes analysis state for LangGraph workflow."""

    thesis_id: str
    rules: list[Rule]
    result: Annotated[list[ThesisMistake], operator.add]


class RuleAgentState(TypedDict):
    """Rule agent state for LangGraph workflow."""

    rule: NotRequired[Rule]
    thesis_id: str
    plan: NotRequired[list[Step]]
    past_steps: NotRequired[Annotated[list[tuple[Step, str]], operator.add]]
    result: NotRequired[list[ThesisMistake]]
