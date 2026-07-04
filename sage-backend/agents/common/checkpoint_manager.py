"""Checkpoint manager for conversation persistence."""

from typing import TYPE_CHECKING
from uuid import UUID

import structlog
from langchain_core.messages import AnyMessage
from langgraph.checkpoint.memory import MemorySaver
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
from langgraph.checkpoint.serde.jsonplus import JsonPlusSerializer
from psycopg.rows import DictRow, dict_row
from psycopg_pool import AsyncConnectionPool

from agents.common.agent_utils import build_workflow_config
from schemas import Rule
from schemas.review_task import ReviewIssue
from utils.config import Config

logger = structlog.get_logger()

# Custom Pydantic types that live in checkpointed graph state (see the review
# graph's `rules`/`result` channels). LangGraph refuses to deserialize types
# outside this allowlist and will hard-block them in a future version, so
# register them explicitly on the checkpointer's serializer.
_ALLOWED_MSGPACK_TYPES = (Rule, ReviewIssue)

if TYPE_CHECKING:
    from psycopg import AsyncConnection


class CheckpointManager:
    """LangGraph checkpoint persistence. Call `setup()` once at startup."""

    _POOL_SIZE = 20

    def __init__(self, config: Config) -> None:
        self.__pool: AsyncConnectionPool[AsyncConnection[DictRow]] | None = None
        self.__checkpointer: AsyncPostgresSaver | MemorySaver | None = None
        self.__config = config

    async def setup(self) -> None:
        """Open the connection pool and prepare the checkpointer schema."""
        logger.info("checkpoint_manager_setup_started")

        serde = JsonPlusSerializer(allowed_msgpack_modules=_ALLOWED_MSGPACK_TYPES)

        if self.__config.environment == "testing":
            logger.info("checkpoint_manager_using_memory_saver", environment="testing")
            self.__checkpointer = MemorySaver(serde=serde)
            logger.info(
                "checkpoint_manager_setup_completed",
                checkpointer_type="MemorySaver",
            )
            return

        self.__pool = AsyncConnectionPool(
            conninfo=f"dbname={self.__config.db_name} user={self.__config.db_user} password={self.__config.db_password} host={self.__config.db_host} port={self.__config.db_port}",
            max_size=self._POOL_SIZE,
            kwargs={
                "prepare_threshold": 0,
                "autocommit": True,
                "row_factory": dict_row,
            },
            open=False,  # Don't auto-open in constructor (deprecated behavior)
        )
        await self.__pool.open(wait=True)

        self.__checkpointer = AsyncPostgresSaver(self.__pool, serde=serde)
        await self.__checkpointer.setup()

        logger.info(
            "checkpoint_manager_setup_completed",
            checkpointer_type="AsyncPostgresSaver",
        )

    def get_checkpointer(self) -> AsyncPostgresSaver | MemorySaver:
        """Raises if `setup()` has not been called yet."""
        if self.__checkpointer is None:
            msg = "CheckpointManager not initialized. Call setup() first."
            raise RuntimeError(msg)

        return self.__checkpointer

    async def get_messages(
        self,
        conversation_id: UUID,
    ) -> list[AnyMessage]:
        checkpointer = self.get_checkpointer()
        tup = await checkpointer.aget_tuple(build_workflow_config(conversation_id))
        if not tup:
            return []

        channel_data = tup.checkpoint.get("channel_values", {})
        messages: list[AnyMessage] = channel_data.get("messages", [])
        return messages

    async def delete_checkpoint(self, conversation_id: UUID) -> None:
        checkpointer = self.get_checkpointer()
        try:
            # MemorySaver uses synchronous delete_thread
            if isinstance(checkpointer, MemorySaver):
                checkpointer.delete_thread(str(conversation_id))
            else:
                await checkpointer.adelete_thread(str(conversation_id))
            logger.debug("checkpoint_deleted", conversation_id=str(conversation_id))
        except Exception as e:
            logger.exception(
                "checkpoint_delete_failed",
                conversation_id=str(conversation_id),
                error=str(e),
            )
            raise

    async def release(self) -> None:
        if self.__pool is None:
            logger.warning("checkpoint_manager_pool_none")
            return

        try:
            await self.__pool.close()
            logger.info("checkpoint_manager_pool_closed")
        except Exception as e:
            logger.exception(
                "checkpoint_manager_pool_close_failed",
                error=str(e),
            )
