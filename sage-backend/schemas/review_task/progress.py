"""Rule-level progress for a review task.

Rules fan out concurrently, so completion order is meaningless; progress is
a plain counter. `rules_completed` is clamped to `rules_total` by the writer
because a resumed run can re-execute a rule whose completion was already
counted before the pause.
"""

from pydantic import BaseModel


class ReviewProgress(BaseModel):
    rules_total: int
    rules_completed: int = 0
