from __future__ import annotations

from typing import TYPE_CHECKING

import structlog
from deepagents import create_deep_agent
from langchain_core.messages import HumanMessage

from agents.common.context import AgentContext
from agents.common.notification_middleware import NotificationMiddleware
from agents.common.providers.factory import ModelFactory
from agents.common.thesis_store import thesis_scope
from agents.prompts import DEEP_AGENT_SYSTEM_PROMPT
from agents.review.tool import review_tool
from exceptions.exceptions import APIKeyNotFoundError, InvalidAPIKeyError
from schemas import Language

logger = structlog.get_logger()

if TYPE_CHECKING:
    from uuid import UUID

    from langgraph.store.base import BaseStore

    from agents.common.checkpoint_manager import CheckpointManager
    from agents.common.notification import Notification
    from db.database import Database
    from schemas.thesis.thesis import ThesisResponse
    from utils import Config

_LANGUAGE_LABEL_MAP = {
    Language.EN: "English (en)",
    Language.ZH_TW: "Traditional Chinese (繁體中文)",
}


class Agent:
    def __init__(  # noqa: PLR0913
        self,
        model_name: str,
        checkpoint_manager: CheckpointManager,
        config: Config,
        notification: Notification,
        database: Database,
        store: BaseStore,
    ) -> None:
        self.__notification = notification
        self._model_name = model_name
        self._checkpoint_manager = checkpoint_manager
        self._config = config
        self._database = database
        self.__store = store

    async def chat(
        self,
        message: str,
        client_id: UUID,
        user_id: UUID,
        conversation_id: UUID,
        thesis: ThesisResponse,
    ) -> None:
        try:
            from core.uow import UnitOfWork  # noqa: PLC0415
            from services.user_config_service import UserConfigService  # noqa: PLC0415

            async with self._database.get_session() as session:
                uow = UnitOfWork(session)
                user_config_service = UserConfigService(uow)
                user_config = await user_config_service.get_or_create_config(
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
                thesis_id=thesis.id,
                user_config=user_config,
            )

            initial_input = {
                "messages": [HumanMessage(content=message)],
            }

            model = ModelFactory.create_chat_model(
                config=provider_config,
                size="large",
            )

            agent_engine = create_deep_agent(
                model=model,
                tools=[review_tool],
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
                store=self.__store,
            )

            async with thesis_scope(self.__store, thesis):
                await agent_engine.ainvoke(  # type: ignore[call-overload]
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
