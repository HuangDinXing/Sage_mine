"""Tests for provider-error classification into localized review issues."""

from uuid import uuid4

from agents.review.error_handling import create_error_response
from agents.review.i18n import ErrorKey, get_message
from schemas import Language, Rule
from schemas.review_task import ReviewIssue

_RULE = Rule(name="rule-a", description="desc")

_OPENAI_INSUFFICIENT_QUOTA_MSG = (
    "Error code: 429 - You exceeded your current quota, please check your "
    "plan and billing details. 'type': 'insufficient_quota'"
)
_GOOGLE_PER_MINUTE_QUOTA_MSG = (
    "429 RESOURCE_EXHAUSTED: You exceeded your current quota. "
    "'quotaId': 'GenerateRequestsPerMinutePerProjectPerModel', "
    "'retryDelay': '17s'"
)


class _FakeHTTPError(Exception):
    def __init__(self, message: str, status_code: int) -> None:
        super().__init__(message)
        self.status_code = status_code


def _classify(exception: Exception) -> list[ReviewIssue]:
    return create_error_response(
        _RULE,
        exception,
        Language.EN,
        user_id=uuid4(),
        thesis_id=uuid4(),
    )


class TestRateLimit429Classification:
    def test_exhausted_quota_gets_dedicated_message(self) -> None:
        issues = _classify(
            _FakeHTTPError(_OPENAI_INSUFFICIENT_QUOTA_MSG, status_code=429),
        )

        assert len(issues) == 1
        assert issues[0].explanation == get_message(
            ErrorKey.QUOTA_EXHAUSTED_EXPLANATION,
            Language.EN,
        )
        assert issues[0].suggestion == get_message(
            ErrorKey.QUOTA_EXHAUSTED_SUGGESTION,
            Language.EN,
        )

    def test_waitable_rate_limit_keeps_rate_limited_message(self) -> None:
        issues = _classify(
            _FakeHTTPError(_GOOGLE_PER_MINUTE_QUOTA_MSG, status_code=429),
        )

        assert len(issues) == 1
        assert issues[0].explanation == get_message(
            ErrorKey.RATE_LIMITED_EXPLANATION,
            Language.EN,
        )
        # The waitable branch surfaces the raw provider message so the user
        # sees the provider's own retry guidance.
        assert "retryDelay" in issues[0].suggestion
