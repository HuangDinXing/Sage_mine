from __future__ import annotations

from typing import TYPE_CHECKING, Any

import structlog
from langchain.agents import create_agent
from langchain.agents.middleware.summarization import SummarizationMiddleware
from langchain_core.messages import AIMessageChunk, HumanMessage

from agents.common.context import AgentContext
from agents.common.notification_middleware import NotificationMiddleware
from agents.common.providers.factory import ModelFactory
from agents.common.thesis_store import thesis_scope
from agents.prompts import CHAT_AGENT_SYSTEM_PROMPT
from agents.review.tool import review_tool
from agents.tools.markdown import (
    grep,
    list_formulas,
    list_headings,
    list_images,
    list_tables,
    read_lines,
)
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


def _chunk_text(chunk: AIMessageChunk) -> str:
    """Extract user-facing text from a message chunk.

    Content may be a plain string or a list of provider content blocks;
    tool-call deltas carry no text and yield an empty string.
    """
    content = chunk.content
    if isinstance(content, str):
        return content

    parts: list[str] = []
    for block in content:
        if isinstance(block, str):
            parts.append(block)
        elif isinstance(block, dict) and block.get("type") == "text":
            parts.append(block.get("text", ""))
    return "".join(parts)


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
            summarization_model = ModelFactory.create_chat_model(
                config=provider_config,
                size="small",
            )

            agent_engine = create_agent(
                model=model,
                tools=[
                    review_tool,
                    list_headings,
                    read_lines,
                    grep,
                    list_images,
                    list_formulas,
                    list_tables,
                ],
                system_prompt=CHAT_AGENT_SYSTEM_PROMPT.format(
                    language_label=language_label,
                ),
                checkpointer=self._checkpoint_manager.get_checkpointer(),
                context_schema=AgentContext,
                middleware=[
                    NotificationMiddleware(
                        notification=self.__notification,
                        client_id=client_id,
                    ),
                    SummarizationMiddleware(
                        model=summarization_model,
                        trigger=("tokens", 100000),
                        keep=("messages", 6),
                        trim_tokens_to_summarize=None,
                    ),
                ],
                store=self.__store,
            )

            async with thesis_scope(self.__store, thesis):
                await self.__stream_response(
                    agent_engine=agent_engine,
                    initial_input=initial_input,
                    conversation_id=conversation_id,
                    context=context,
                    client_id=client_id,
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

    async def __stream_response(
        self,
        agent_engine: Any,
        initial_input: dict[str, Any],
        conversation_id: UUID,
        context: AgentContext,
        client_id: UUID,
    ) -> None:
        """Run the agent and forward LLM tokens as message_start/chunk/end events."""
        current_message_id: str | None = None

        try:
            async for chunk, _metadata in agent_engine.astream(
                input=initial_input,
                config={
                    "configurable": {
                        "thread_id": str(conversation_id),
                    },
                },
                context=context,
                stream_mode="messages",
            ):
                if not isinstance(chunk, AIMessageChunk):
                    continue

                text = _chunk_text(chunk)
                if not text:
                    continue

                if chunk.id != current_message_id:
                    if current_message_id is not None:
                        await self.__notification.send_message_end(client_id)
                    current_message_id = chunk.id
                    await self.__notification.send_message_start(client_id)

                await self.__notification.send_message_chunk(client_id, text)
        finally:
            if current_message_id is not None:
                await self.__notification.send_message_end(client_id)
