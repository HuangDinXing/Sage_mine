#!/usr/bin/env python3

from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables.config import RunnableConfig
from pydantic import BaseModel, Field

from agents.common.models import AgentModel


class ContentModification(BaseModel):
    """Represents a single operation to modify the content.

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
        description="Operation type - must be 'add', 'replace', or 'delete'.",
    )
    context: str | None = Field(
        default=None,
        description="For 'add' operations, the original text before insertion point for positioning. Null for other operations.",
    )
    old: str | None = Field(
        default=None,
        description="Original text to be replaced or deleted. Null for 'add' operations.",
    )
    new: str | None = Field(
        default=None,
        description="New text to add or replace with. Null for 'delete' operations.",
    )


SYSTEM_PROMPT_TEMPLATE = """<role>Markdown Diff 格式轉換器</role>

<instructions>
- 你的核心任務是將一份包含 Markdown diff 格式修改建議的文本，轉換為一組結構化的修改操作。
</instructions>
"""

HUMAN_PROMPT_TEMPLATE = """<markdown-diff-content>{content}</markdown-diff-content>"""


class DiffToOperation:
    def __init__(
        self,
        model: AgentModel,
    ) -> None:
        structured_llm = model.with_structured_output(ContentModification)

        prompt_chain = ChatPromptTemplate.from_messages(
            [
                ("system", SYSTEM_PROMPT_TEMPLATE),
                ("human", HUMAN_PROMPT_TEMPLATE),
            ],
        )

        self.__generator = prompt_chain | structured_llm

    async def ainvoke(self, content: str) -> ContentModification:
        return await self.__generator.ainvoke(
            {"content": content},
            config=RunnableConfig(tags=["diff_to_operation"]),
        )
