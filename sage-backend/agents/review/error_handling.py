from uuid import UUID

import structlog
from google.genai.errors import ClientError, ServerError
from langchain_google_genai.chat_models import ChatGoogleGenerativeAIError
from langgraph.errors import GraphRecursionError

from agents.review.i18n import ErrorKey, get_message
from schemas import Language, Rule
from schemas.review_task import ReviewIssue

logger = structlog.get_logger()

_HTTP_RATE_LIMIT_EXCEEDED = 429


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

    cause = getattr(exception, "__cause__", None) or getattr(
        exception,
        "__context__",
        None,
    )

    # Provider 5xx: transient service failure, not a bug — after the model-call
    # retry middleware has already exhausted its attempts.
    server_error = next(
        (e for e in (exception, cause) if isinstance(e, ServerError)),
        None,
    )
    if server_error is not None:
        logger.warning(
            "rule_analysis_server_error",
            **_log_kwargs(rule, user_id, thesis_id),
            http_code=server_error.code,
            error_message=server_error.message,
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

    is_client_error = isinstance(
        exception,
        ChatGoogleGenerativeAIError,
    ) and isinstance(cause, ClientError)

    if not is_client_error:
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

    http_code = cause.code if cause else None
    message = cause.message if cause else "Unknown error"

    if http_code == _HTTP_RATE_LIMIT_EXCEEDED:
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
