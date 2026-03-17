from __future__ import annotations

from typing import TYPE_CHECKING

from deepagents import create_deep_agent
from langchain_core.messages import HumanMessage

from agents.common.context import AgentContext
from agents.common.notification_middleware import NotificationMiddleware
from agents.common.providers.factory import ModelFactory
from agents.mistakes_analysis.tool import mistakes_analysis_tool
from exceptions.exceptions import APIKeyNotFoundError, InvalidAPIKeyError
from models import Language
from utils.logging_config import get_logger

logger = get_logger(__name__)

if TYPE_CHECKING:
    from uuid import UUID

    from agents.common.checkpoint_manager import CheckpointManager
    from agents.common.notification import Notification
    from db.database import Database
    from models.thesis.thesis import ThesisResponse
    from services.user_config_service import UserConfigService
    from utils import Config

_LANGUAGE_LABEL_MAP = {
    Language.EN: "English (en)",
    Language.ZH_TW: "Traditional Chinese (繁體中文)",
}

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
3. **Present Results**: The tool returns a detailed report with rule violations found
4. **Follow Up**: Summarize key findings and ask if the user needs clarification or further help
</workflow>

<output_requirements>
**Language**: All responses MUST be in {language_label}.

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
    def __init__(  # noqa: PLR0913
        self,
        model_name: str,
        checkpoint_manager: CheckpointManager,
        config: Config,
        notification: Notification,
        database: Database,
        user_config_service: UserConfigService,
    ) -> None:
        self.__notification = notification
        self._model_name = model_name
        self._checkpoint_manager = checkpoint_manager
        self._config = config
        self._database = database
        self._user_config_service = user_config_service

    async def chat(
        self,
        message: str,
        client_id: UUID,
        user_id: UUID,
        conversation_id: UUID,
        thesis: ThesisResponse,
    ) -> None:
        try:
            async with self._database.get_session() as session:
                user_config = await self._user_config_service.get_or_create_config(
                    session=session,
                    user_id=user_id,
                )

            language_label = _LANGUAGE_LABEL_MAP.get(
                user_config.language,
                _LANGUAGE_LABEL_MAP[Language.ZH_TW],
            )

            # Get provider config from user settings
            provider_config = user_config.provider_config
            if provider_config is None:
                msg = "LLM provider not configured. Please set up your provider in settings."
                await self.__notification.send_error(client_id, msg)
                return

            context = AgentContext(
                thesis=thesis,
                user_config=user_config,
            )

            initial_input = {
                "messages": [HumanMessage(content=message)],
            }

            model = ModelFactory.create_chat_model(config=provider_config)

            agent_engine = create_deep_agent(
                model=model,
                tools=[mistakes_analysis_tool],
                system_prompt=DEEP_AGENT_SYSTEM_PROMPT.format(
                    language_label=language_label,
                ),
                checkpointer=self._checkpoint_manager.get_checkpointer(),
                context_schema=AgentContext,
                middleware=[
                    NotificationMiddleware(
                        notification=self.__notification,
                        client_id=client_id,
                    ),
                ],
            )

            await agent_engine.ainvoke(
                input=initial_input,
                config={
                    "configurable": {
                        "thread_id": str(conversation_id),
                    },
                },
                context=context,  # type: ignore[arg-type]
            )
        except APIKeyNotFoundError:
            await self.__notification.send_error(
                client_id,
                "No API key found for your account. Please set up your API key to continue using the service.",
            )
        except InvalidAPIKeyError:
            await self.__notification.send_error(
                client_id,
                "Your API key is invalid. Please update your API key to continue using the service.",
            )
        except Exception as e:
            logger.exception(
                "agent_chat_processing_error",
                client_id=str(client_id),
                conversation_id=str(conversation_id),
                error=str(e),
            )

            await self.__notification.send_error(
                client_id,
                "An error occurred while processing your request. Please try again later.",
            )

            raise
