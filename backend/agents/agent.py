from typing import Any
from uuid import UUID

from deepagents import create_deep_agent
from langchain_core.messages import HumanMessage

from agents.common.agent_utils import build_workflow_config
from agents.common.checkpoint_manager import CheckpointManager
from agents.common.context import AgentContext
from agents.common.models import AgentModel
from agents.common.notification import Notification
from agents.common.notification_middleware import (
    notification_after_model_middleware,
    notification_wrap_tool_call_middleware,
)
from agents.mistakes_analysis import mistakes_analysis_tool
from models.thesis.thesis import Thesis
from utils import logger

DEEP_AGENT_SYSTEM_PROMPT = """<role>
You are a thesis writing assistant responsible for helping users improve their academic documents.
Your job is to answer thesis-related questions and run comprehensive mistake analysis when requested.
</role>

<context>
Users interact with you about their thesis documents.
The thesis content is already loaded in the system - you do not need users to provide it.
You have access to a mistake analysis tool that checks the thesis against predefined formatting and content rules.
</context>

<workflow>
1. **Understand Request**: Determine if the user wants thesis analysis or general advice
2. **Execute Analysis**: When analysis is needed, use the mistakes_analysis_tool to check the thesis
3. **Present Results**: The tool returns a detailed Chinese report with rule violations found
4. **Follow Up**: Summarize key findings and ask if the user needs clarification or further help
</workflow>

<output_requirements>
**Language**: Respond in the same language as the user (Traditional Chinese if they use Chinese).

When presenting analysis results:
- Highlight the most critical issues first
- Group related issues if helpful
- Offer to explain any specific violation in more detail

For general questions, provide clear and actionable advice.
</output_requirements>

<guidelines>
- Never ask users to paste or provide thesis content; it is already available to the tools
- The mistakes_analysis_tool checks rules defined in the system (e.g., IEEE reference format)
- If the tool finds no violations, reassure the user their thesis meets the checked criteria
- For questions outside the tool's scope, provide helpful general guidance
</guidelines>
"""


class Agent:
    def __init__(
        self,
        model: AgentModel,
        checkpoint_manager: CheckpointManager,
        notification: Notification,
    ) -> None:
        self.__notification = notification

        self.__agent_engine = create_deep_agent(
            model=model,
            tools=[mistakes_analysis_tool],
            system_prompt=DEEP_AGENT_SYSTEM_PROMPT,
            checkpointer=checkpoint_manager.get_checkpointer(),
            context_schema=AgentContext,
            middleware=[
                notification_after_model_middleware,
                notification_wrap_tool_call_middleware,
            ],
        )

    async def chat(
        self,
        message: str,
        client_id: str,
        conversation_id: UUID,
        thesis: Thesis,
    ) -> dict[str, Any]:
        try:
            from containers import ApplicationContainer  # noqa: PLC0415

            container = ApplicationContainer()
            thesis_vector = container.thesis_vector()
            config = build_workflow_config(conversation_id)

            context = AgentContext(
                client_id=client_id,
                thesis=thesis,
                thesis_vector=thesis_vector,
                notification=self.__notification,
            )

            initial_input = {
                "messages": [HumanMessage(content=message)],
            }

            await self.__agent_engine.ainvoke(
                input=initial_input,
                config=config,
                context=context,
            )
        except Exception as e:
            msg = f"Client: {client_id}, Conversation: {conversation_id}"

            logger.error(
                "Agent chat processing error - %s: %s",
                msg,
                str(e),
                exc_info=True,
            )

            await self.__notification.send_error(
                client_id,
                "An error occurred while processing your request. Please try again later.",
            )

            raise
