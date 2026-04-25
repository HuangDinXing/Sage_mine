from typing import Any

import structlog
from langchain_core.messages import AIMessage
from langchain_core.runnables import Runnable, RunnableConfig
from langgraph.errors import GraphRecursionError

logger = structlog.get_logger()

_RECURSION_NOTICE = (
    "The subagent reached its step limit before finishing the task. "
    "The task was likely too broad or open-ended. "
    "Break it into smaller, more focused subtasks "
    "(e.g. narrow the search scope, target specific sections or pages, "
    "or split by category) and dispatch them again."
)

class RecursionGuard(Runnable[Any, dict[str, Any]]):
    """Wraps a sub-agent runnable so a `GraphRecursionError` becomes a textual reply.

    `SubAgentMiddleware` extracts `result["messages"][-1].text` and returns it to
    the parent agent as a `ToolMessage`. By catching the recursion error here and
    returning a synthetic state, the parent agent receives readable feedback and
    can re-dispatch a smaller task instead of failing outright.

    Input type is `Any` to accept any sub-agent state schema (e.g.
    `CompiledStateGraph` with its own input type); output is the state dict that
    `SubAgentMiddleware` expects.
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
        except GraphRecursionError:
            logger.warning("subagent_recursion_limit_exceeded", subagent=self._name)
            return {"messages": [AIMessage(_RECURSION_NOTICE)]}

    async def ainvoke(
        self,
        input: Any,  # noqa: A002
        config: RunnableConfig | None = None,
        **kwargs: Any,
    ) -> dict[str, Any]:
        try:
            return await self._runnable.ainvoke(input, config, **kwargs)
        except GraphRecursionError:
            logger.warning("subagent_recursion_limit_exceeded", subagent=self._name)
            return {"messages": [AIMessage(_RECURSION_NOTICE)]}
