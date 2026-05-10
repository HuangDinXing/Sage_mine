"""Checkpoint manager for conversation persistence."""

from typing import TYPE_CHECKING
from uuid import UUID

import structlog
from langchain_core.messages import AnyMessage
from langgraph.checkpoint.memory import MemorySaver
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
from psycopg.rows import DictRow, dict_row
from psycopg_pool import AsyncConnectionPool

from agents.common.agent_utils import build_workflow_config
from utils.config import Config

logger = structlog.get_logger()

if TYPE_CHECKING:
    from psycopg import AsyncConnection


class CheckpointManager:
    """Manages checkpoint persistence."""

    _POOL_SIZE = 20

    def __init__(self, config: Config) -> None:
        """Initialize CheckpointManager. Call setup() to initialize async resources."""
        self.__pool: AsyncConnectionPool[AsyncConnection[DictRow]] | None = None
        self.__checkpointer: AsyncPostgresSaver | MemorySaver | None = None
        self.__config = config

    async def setup(self) -> None:
        """Initialize async database resources.

        Should be called during application startup to set up connection pool and checkpointer.

        Args:
            database: Database instance injected from container

        Raises:
            Exception: If database connection or checkpointer setup fails.
        """
        logger.info("checkpoint_manager_setup_started")

        # Use MemorySaver for testing environment
        if self.__config.environment == "testing":
            logger.info("checkpoint_manager_using_memory_saver", environment="testing")
            self.__checkpointer = MemorySaver()
            logger.info(
                "checkpoint_manager_setup_completed",
                checkpointer_type="MemorySaver",
            )
            return

        # Use PostgreSQL for production/dev environments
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

        self.__checkpointer = AsyncPostgresSaver(self.__pool)
        await self.__checkpointer.setup()

        logger.info(
            "checkpoint_manager_setup_completed",
            checkpointer_type="AsyncPostgresSaver",
        )

    def get_checkpointer(self) -> AsyncPostgresSaver | MemorySaver:
        """Get the checkpointer for LangGraph agents.

        Raises:
            RuntimeError: If setup() has not been called yet.
        """
        if self.__checkpointer is None:
            msg = "CheckpointManager not initialized. Call setup() first."
            raise RuntimeError(msg)

        return self.__checkpointer

    async def get_messages(
        self,
        conversation_id: UUID,
    ) -> list[AnyMessage]:
        """Retrieve messages from conversation checkpoint.

        Args:
            conversation_id: Conversation identifier.

        Returns:
            List of conversation messages. Returns empty list if no checkpoint found.

        Raises:
            RuntimeError: If setup() has not been called yet.
        """
        if self.__checkpointer is None:
            msg = "CheckpointManager not initialized. Call setup() first."
            raise RuntimeError(msg)

        config = build_workflow_config(conversation_id)

        checkpoint_tuple = await self.__checkpointer.aget_tuple(config)

        if not checkpoint_tuple:
            return []

        current_checkpoint = checkpoint_tuple.checkpoint
        channel_data = current_checkpoint.get("channel_values", {})
        messages: list[AnyMessage] = channel_data.get("messages", [])

        return messages

    async def delete_checkpoint(self, conversation_id: UUID) -> None:
        """Delete conversation checkpoint data.

        Args:
            conversation_id: Conversation identifier.

        Raises:
            RuntimeError: If setup() has not been called yet.
            Exception: If deletion fails.
        """
        if self.__checkpointer is None:
            msg = "CheckpointManager not initialized. Call setup() first."
            raise RuntimeError(msg)

        try:
            # MemorySaver uses synchronous delete_thread
            if isinstance(self.__checkpointer, MemorySaver):
                self.__checkpointer.delete_thread(str(conversation_id))
            else:
                await self.__checkpointer.adelete_thread(str(conversation_id))
            logger.debug("checkpoint_deleted", conversation_id=str(conversation_id))
        except Exception as e:
            logger.exception(
                "checkpoint_delete_failed",
                conversation_id=str(conversation_id),
                error=str(e),
            )
            raise

    async def release(self) -> None:
        """Close the database connection pool and release resources."""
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
