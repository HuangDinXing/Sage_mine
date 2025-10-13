import operator
from typing import Annotated

from pydantic import BaseModel, Field
from typing_extensions import TypedDict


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


class ThesisMistake(BaseModel):
    """論文錯誤

    Attributes:
        rule_type (str): 規則的名字或描述，不得為空
        location (str): 錯誤位置對應的完整章節，不得為空
        explanation (str): 詳細說明不符合規則的原因，不得為空
        original_content (str): 論文中出現錯誤的內容片段，前後文最多三行，如果沒有原始內容需要說明原因。
        modified_content (str): 論文中修正錯誤後的內容片段，前後文最多三行，如果沒辦法修改需要說明原因。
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
    original_content: str = Field(
        title="修正錯誤前的內容",
        description="論文中出現錯誤的內容片段，前後文最多三行，如果沒有原始內容需要說明原因。",
    )
    modified_content: str = Field(
        title="修正錯誤後的內容",
        description="論文中修正錯誤後的內容片段，前後文最多三行，如果沒辦法修改需要說明原因。",
    )


class MistakesAnalysisState(TypedDict):
    thesis_id: str
    rules: list[Rule]
    rule_results: Annotated[list[ThesisMistake], operator.add]
    final_report: str


class RuleAgentState(TypedDict):
    rule: Rule
    thesis_id: str
    plan: list[str]
    past_steps: Annotated[list[tuple[str, str]], operator.add]
    result: list[ThesisMistake]
