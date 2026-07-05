from uuid import UUID

import structlog
from langgraph.errors import GraphRecursionError

from agents.providers.model_retry import (
    is_transient_provider_error,
    provider_status_code,
)
from agents.providers.rate_limiting import is_quota_exhausted_error
from agents.review.i18n import ErrorKey, get_message
from schemas import Language, Rule
from schemas.review_task import ReviewIssue

logger = structlog.get_logger()

_HTTP_RATE_LIMIT_EXCEEDED = 429
_HTTP_SERVER_ERROR_MIN = 500

_MAX_CAUSE_DEPTH = 3


def _log_kwargs(
    rule: Rule,
    user_id: UUID,
    thesis_id: UUID,
) -> dict[str, str | None]:
    return {
        "rule": rule.name,
        "user_id": str(user_id) if user_id else None,
        "thesis_id": str(thesis_id) if thesis_id else None,
    }


def _classify_provider_error(
    exception: Exception,
) -> tuple[int, BaseException] | None:
    """First exception in the cause chain carrying an HTTP status code."""
    current: BaseException | None = exception
    for _ in range(_MAX_CAUSE_DEPTH):
        if current is None:
            return None
        code = provider_status_code(current)
        if code is not None:
            return code, current
        current = current.__cause__ or current.__context__
    return None


def create_timeout_response(
    rule: Rule,
    language: Language,
    timeout: int,
    user_id: UUID,
    thesis_id: UUID,
) -> list[ReviewIssue]:
    logger.warning(
        "rule_analysis_timeout",
        **_log_kwargs(rule, user_id, thesis_id),
        timeout=timeout,
    )
    return [
        ReviewIssue(
            rule_type=rule.name,
            location=get_message(ErrorKey.UNKNOWN_LOCATION, language),
            explanation=get_message(
                ErrorKey.TIMEOUT_EXPLANATION,
                language,
                timeout=timeout,
            ),
            suggestion=get_message(ErrorKey.TIMEOUT_SUGGESTION, language),
        ),
    ]


def create_error_response(
    rule: Rule,
    exception: Exception,
    language: Language,
    user_id: UUID,
    thesis_id: UUID,
) -> list[ReviewIssue]:
    """Classify the exception and return an appropriate localized error response."""
    unknown_location = get_message(ErrorKey.UNKNOWN_LOCATION, language)

    if isinstance(exception, GraphRecursionError):
        logger.warning(
            "rule_analysis_recursion_limit_exceeded",
            **_log_kwargs(rule, user_id, thesis_id),
        )
        return [
            ReviewIssue(
                rule_type=rule.name,
                location=unknown_location,
                explanation=get_message(
                    ErrorKey.RECURSION_EXCEEDED_EXPLANATION,
                    language,
                ),
                suggestion=get_message(
                    ErrorKey.RECURSION_EXCEEDED_SUGGESTION,
                    language,
                ),
            ),
        ]

    classified = _classify_provider_error(exception)

    # Reaching here means the model-call retry middleware already exhausted
    # its attempts on this failure.
    if (classified is not None and classified[0] >= _HTTP_SERVER_ERROR_MIN) or (
        classified is None and is_transient_provider_error(exception)
    ):
        logger.warning(
            "rule_analysis_server_error",
            **_log_kwargs(rule, user_id, thesis_id),
            http_code=classified[0] if classified else None,
            error_message=str(classified[1] if classified else exception),
        )
        return [
            ReviewIssue(
                rule_type=rule.name,
                location=unknown_location,
                explanation=get_message(
                    ErrorKey.SERVER_ERROR_EXPLANATION,
                    language,
                ),
                suggestion=get_message(
                    ErrorKey.SERVER_ERROR_SUGGESTION,
                    language,
                ),
            ),
        ]

    if classified is None:
        logger.exception(
            "rule_analysis_failed",
            **_log_kwargs(rule, user_id, thesis_id),
            error_type="unexpected",
        )
        return [
            ReviewIssue(
                rule_type=rule.name,
                location=unknown_location,
                explanation=get_message(
                    ErrorKey.ANALYSIS_FAILED_EXPLANATION,
                    language,
                ),
                suggestion=get_message(
                    ErrorKey.ANALYSIS_FAILED_SUGGESTION,
                    language,
                ),
            ),
        ]

    http_code, cause = classified
    message = str(cause)

    if http_code == _HTTP_RATE_LIMIT_EXCEEDED:
        # Same status code, different meaning: exhausted quota (billing,
        # daily caps) is a user-actionable condition, not congestion, and
        # skipped the rate-limit retry middleware to fail fast.
        if is_quota_exhausted_error(exception):
            logger.warning(
                "rule_analysis_quota_exhausted",
                **_log_kwargs(rule, user_id, thesis_id),
                http_code=http_code,
                error_message=message,
            )
            return [
                ReviewIssue(
                    rule_type=rule.name,
                    location=unknown_location,
                    explanation=get_message(
                        ErrorKey.QUOTA_EXHAUSTED_EXPLANATION,
                        language,
                    ),
                    suggestion=get_message(
                        ErrorKey.QUOTA_EXHAUSTED_SUGGESTION,
                        language,
                    ),
                ),
            ]
        logger.warning(
            "rule_analysis_rate_limited",
            **_log_kwargs(rule, user_id, thesis_id),
            http_code=http_code,
        )
        return [
            ReviewIssue(
                rule_type=rule.name,
                location=unknown_location,
                explanation=get_message(
                    ErrorKey.RATE_LIMITED_EXPLANATION,
                    language,
                ),
                suggestion=message,
            ),
        ]

    logger.exception(
        "rule_analysis_client_error",
        **_log_kwargs(rule, user_id, thesis_id),
        http_code=http_code,
        error_message=message,
    )
    return [
        ReviewIssue(
            rule_type=rule.name,
            location=unknown_location,
            explanation=get_message(ErrorKey.CLIENT_ERROR_EXPLANATION, language),
            suggestion=message,
        ),
    ]
