from typing import Any

import structlog
from langchain_core.messages import AIMessage
from langchain_core.runnables import Runnable, RunnableConfig
from langgraph.errors import GraphRecursionError

logger = structlog.get_logger()

_FAILURE_NOTICE = (
    "The subagent failed to complete the task ({reason}). "
    "Retry with a smaller, more focused task, or split the work "
    "into smaller subtasks before dispatching again."
)


def _failure_reason(exc: Exception) -> str:
    if isinstance(exc, GraphRecursionError):
        return "step limit reached"
    return f"unexpected error ({type(exc).__name__})"


class RunnableErrorBoundary(Runnable[Any, dict[str, Any]]):
    """Wraps a sub-agent runnable so any exception during execution becomes a
    `SubAgentMiddleware`-compatible state dict instead of propagating to the
    parent agent. Borrowed from React's error-boundary pattern: failures stop
    here.

    `SubAgentMiddleware` reads `result["messages"][-1].text` and surfaces it to
    the parent agent as a `ToolMessage`, so the parent receives a readable
    retry instruction instead of crashing.

    `GraphRecursionError` is logged as a warning (an expected outcome of
    open-ended sub-agent tasks); everything else is logged via
    `logger.exception` so the full traceback is preserved for diagnosis.
    """

    def __init__(self, runnable: Runnable[Any, dict[str, Any]], name: str) -> None:
        self._runnable = runnable
        self._name = name

    def invoke(
        self,
        input: Any,  # noqa: A002
        config: RunnableConfig | None = None,
        **kwargs: Any,
    ) -> dict[str, Any]:
        try:
            return self._runnable.invoke(input, config, **kwargs)
        except Exception as e:
            return self.__handle(e)

    async def ainvoke(
        self,
        input: Any,  # noqa: A002
        config: RunnableConfig | None = None,
        **kwargs: Any,
    ) -> dict[str, Any]:
        try:
            return await self._runnable.ainvoke(input, config, **kwargs)
        except Exception as e:
            return self.__handle(e)

    def __handle(self, exc: Exception) -> dict[str, Any]:
        if isinstance(exc, GraphRecursionError):
            logger.warning("error_boundary_recursion_limit", name=self._name)
        else:
            logger.exception(
                "error_boundary_unhandled_error",
                name=self._name,
                error_type=type(exc).__name__,
                exc_info=exc,
            )

        reason = _failure_reason(exc)
        return {"messages": [AIMessage(_FAILURE_NOTICE.format(reason=reason))]}
