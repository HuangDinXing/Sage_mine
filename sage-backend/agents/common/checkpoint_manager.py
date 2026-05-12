"""Checkpoint manager for conversation persistence."""

from typing import TYPE_CHECKING, Any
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
    from collections.abc import Iterator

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

        if self.__config.environment == "testing":
            logger.info("checkpoint_manager_using_memory_saver", environment="testing")
            self.__checkpointer = MemorySaver()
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

        self.__checkpointer = AsyncPostgresSaver(self.__pool)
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

    async def read_channel_partial(
        self,
        conversation_id: UUID,
        channel: str,
    ) -> list[Any]:
        """Read items written to a channel, including in-flight pending writes.

        Returns applied channel values (from completed supersteps) followed by
        pending writes from nodes that finished within an in-flight superstep —
        e.g. parallel fan-out where some branches completed before cancellation.

        Returns an empty list if no checkpoint exists or on read failure.
        """
        checkpointer = self.get_checkpointer()
        try:
            tup = await checkpointer.aget_tuple(build_workflow_config(conversation_id))
        except Exception as e:
            logger.warning(
                "checkpoint_read_channel_partial_failed",
                conversation_id=str(conversation_id),
                channel=channel,
                error=str(e),
            )
            return []

        if tup is None:
            return []

        return list(self._iter_channel_items(tup, channel))

    @staticmethod
    def _iter_channel_items(tup: Any, channel: str) -> "Iterator[Any]":
        applied = tup.checkpoint.get("channel_values", {}).get(channel, [])
        if isinstance(applied, list):
            yield from applied

        for _task_id, write_channel, value in tup.pending_writes or []:
            if write_channel != channel:
                continue
            if isinstance(value, list):
                yield from value
            else:
                yield value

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
