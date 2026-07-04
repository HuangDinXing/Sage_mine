from __future__ import annotations

from typing import TYPE_CHECKING
from uuid import uuid4

from dependency_injector.wiring import Provide, inject
from langchain.tools import ToolRuntime, tool

from agents.common.context import AgentContext  # noqa: TC001
from agents.common.thesis_store import get_thesis
from core.uow import UnitOfWork
from schemas.review_task import ReviewIssue, ReviewTaskStatus
from schemas.thesis.thesis import ThesisResponse  # noqa: TC001
from schemas.user.user_config import UserConfigResponse  # noqa: TC001

if TYPE_CHECKING:
    from agents.common.checkpoint_manager import CheckpointManager
    from agents.review.review_orchestrator import ReviewOrchestrator
    from db.database import Database

from .report import generate_report

_REVIEW_IN_PROGRESS_MSG = (
    "A full review of this thesis is already running in the background; its "
    "results will appear in the review panel when it finishes. Do not start "
    "another review — tell the user one is in progress and to wait for it "
    "(or stop it first if they want a fresh run)."
)

REVIEW_TOOL_DESC = """\
Review the thesis against predefined formatting and content rules.

Use this tool when:
- User requests a thesis review, quality check, or compliance check
- User asks to "check my thesis", "find errors", or "review formatting"
- Preparing the thesis for submission and need compliance verification

Returns a report localized to the user's configured language, with each violation containing:
- `rule_type`: The rule that was violated (e.g., "Reference格式")
- `location`: Full path where the issue was found (e.g., "第三章 > 第 3.2 節")
- `explanation`: Why this violates the rule with evidence
- `suggestion`: Concrete fix the author can apply

Example output (zh-TW):
  # 論文審查報告
  ## 錯誤 1
  ### 錯誤類型: Reference格式
  ### 錯誤位置: 參考文獻 > 第 5 條
  ### 錯誤解釋: 該參考文獻未遵循 IEEE 格式...
  ### 修改建議: 將格式修改為...

If no violations found, returns a message indicating no issues were found.

Note: Rules are defined in the system configuration. The analysis covers text, images,
tables, and formulas using specialized sub-analyzers."""


@inject
async def review(
    thesis: ThesisResponse,
    user_config: UserConfigResponse,
    review_orchestrator: ReviewOrchestrator = Provide["review_orchestrator"],
    checkpoint_manager: CheckpointManager = Provide["checkpoint_manager"],
    database: Database = Provide["database"],
) -> str:
    # A background review dispatched over HTTP runs minutes-long and does not
    # know about this tool; without the guard the same thesis gets reviewed
    # twice concurrently at double cost. (The reverse direction stays open:
    # this inline run writes no task row, so an HTTP dispatch cannot see it.)
    async with database.get_session() as session:
        task = await UnitOfWork(session).review_tasks.get_by_thesis_id(thesis.id)
    if task is not None and task.status == ReviewTaskStatus.PROCESSING:
        return _REVIEW_IN_PROGRESS_MSG

    task_id = uuid4()
    try:

        async def _noop(_: list[ReviewIssue]) -> None:
            return

        issues = await review_orchestrator.ainvoke(
            thesis=thesis,
            user_config=user_config,
            task_id=task_id,
            on_partial=_noop,
        )
    finally:
        await checkpoint_manager.delete_checkpoint(task_id)

    return generate_report(issues, user_config.language)


@tool(description=REVIEW_TOOL_DESC)
async def review_tool(runtime: ToolRuntime[AgentContext]) -> str:
    assert runtime.store is not None
    thesis = await get_thesis(runtime.store, runtime.context.thesis_id)

    return await review(thesis, runtime.context.user_config)
