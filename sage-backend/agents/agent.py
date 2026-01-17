from __future__ import annotations

from typing import TYPE_CHECKING

from deepagents import create_deep_agent
from langchain_core.messages import HumanMessage
from langchain_google_genai import ChatGoogleGenerativeAI

from agents.common.context import AgentContext
from agents.common.notification_middleware import (
    notification_after_model_middleware,
    notification_wrap_tool_call_middleware,
)
from agents.mistakes_analysis import mistakes_analysis_tool
from agents.mistakes_analysis.rule_parser import rules_to_string
from exceptions.exceptions import APIKeyNotFoundError, InvalidAPIKeyError
from models import Language
from utils.logging_config import get_logger
from utils.thesis_vector import ThesisVector

logger = get_logger(__name__)

if TYPE_CHECKING:
    from uuid import UUID

    from agents.common.checkpoint_manager import CheckpointManager
    from agents.common.notification import Notification
    from db.database import Database
    from models.thesis.thesis import ThesisResponse
    from services.api_key_service import APIKeyService
    from services.api_key_validator import APIKeyValidator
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
        api_key_service: APIKeyService,
        api_key_validator: APIKeyValidator,
        user_config_service: UserConfigService,
    ) -> None:
        self.__notification = notification
        self._model_name = model_name
        self._checkpoint_manager = checkpoint_manager
        self._config = config
        self._database = database
        self._api_key_service = api_key_service
        self._api_key_validator = api_key_validator
        self._user_config_service = user_config_service

    async def get_user_api_key(self, user_id: UUID) -> str:
        try:
            async with self._database.get_session() as session:
                api_key = await self._api_key_service.get_api_key_for_user(
                    session=session,
                    user_id=user_id,
                )
        except Exception as e:
            raise APIKeyNotFoundError from e

        valid = await self._api_key_validator.validate_api_key(api_key)

        if not valid:
            raise InvalidAPIKeyError

        return api_key

    async def chat(
        self,
        message: str,
        client_id: UUID,
        user_id: UUID,
        conversation_id: UUID,
        thesis: ThesisResponse,
    ) -> None:
        try:
            api_key = await self.get_user_api_key(user_id=user_id)

            async with self._database.get_session() as session:
                user_config = await self._user_config_service.get_or_create_config(
                    session=session,
                    user_id=user_id,
                )

            # Convert string to Language enum
            user_language = Language(user_config.language)
            language_label = _LANGUAGE_LABEL_MAP.get(
                user_language,
                _LANGUAGE_LABEL_MAP[Language.ZH_TW],
            )

            # Create user-specific ThesisVector instance
            thesis_vector = ThesisVector(config=self._config, api_key=api_key)

            # Convert custom_rules back to string format for AgentContext
            custom_rules_str = None
            if user_config.custom_rules:
                custom_rules_str = rules_to_string(user_config.custom_rules)

            context = AgentContext(
                client_id=client_id,
                user_id=user_id,
                api_key=api_key,
                thesis=thesis,
                thesis_vector=thesis_vector,
                notification=self.__notification,
                language=user_language,
                custom_rules=custom_rules_str,
            )

            initial_input = {
                "messages": [HumanMessage(content=message)],
            }

            model = ChatGoogleGenerativeAI(
                model=self._model_name,
                api_key=api_key,
                temperature=0,
            )

            agent_engine = create_deep_agent(
                model=model,
                tools=[mistakes_analysis_tool],
                system_prompt=DEEP_AGENT_SYSTEM_PROMPT.format(
                    language_label=language_label,
                ),
                checkpointer=self._checkpoint_manager.get_checkpointer(),
                context_schema=AgentContext,
                middleware=[
                    notification_after_model_middleware,
                    notification_wrap_tool_call_middleware,
                ],
            )

            await agent_engine.ainvoke(
                input=initial_input,
                config={
                    "configurable": {
                        "thread_id": str(conversation_id),
                    },
                },
                context=context,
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
