"""Structlog configuration for structured logging.

Provides structured logging with context variables, environment-based
configuration, and ELK Stack compatible JSON output.

Usage:
    from utils.logging_config import get_logger, setup_logging

    setup_logging()
    logger = get_logger(__name__)
    logger.info("user_logged_in", user_id=str(user_id))
"""

import logging
import os
from typing import cast

import structlog
from structlog.typing import EventDict, WrappedLogger


def add_logger_name(
    logger: WrappedLogger,
    method_name: str,  # noqa: ARG001
    event_dict: EventDict,
) -> EventDict:
    """Add logger name to event dict.

    Custom processor that adds the logger name to structured log output.

    Args:
        logger: The wrapped logger instance
        method_name: The name of the method called (debug, info, etc.)
        event_dict: The event dictionary containing log data

    Returns:
        Modified event_dict with 'logger' field added
    """
    event_dict["logger"] = logger.name
    return event_dict


def get_processors() -> list[structlog.typing.Processor]:
    """Get processor pipeline for structured logging.

    Returns:
        List of processors in the correct order
    """
    base_processors: list[structlog.typing.Processor] = [
        structlog.contextvars.merge_contextvars,
        add_logger_name,
        structlog.processors.add_log_level,
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.stdlib.ProcessorFormatter.wrap_for_formatter,
    ]

    return base_processors


def configure_structlog(
    log_level: int = logging.DEBUG,
    *,
    use_json: bool = False,
) -> None:
    """Configure structlog with proper processors.

    Args:
        log_level: The logging level (default: logging.DEBUG)
        use_json: If True, use JSON renderer. If False, use console renderer.
    """
    if use_json:
        # Production: JSON output for ELK Stack
        renderer: structlog.typing.Processor = structlog.processors.JSONRenderer()
    else:
        # Development: Console output with colors
        renderer = structlog.dev.ConsoleRenderer()

    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            add_logger_name,
            structlog.stdlib.add_log_level,
            structlog.stdlib.add_logger_name,
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.StackInfoRenderer(),
            structlog.processors.format_exc_info,
            structlog.stdlib.ProcessorFormatter.wrap_for_formatter,
        ],
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        wrapper_class=structlog.stdlib.BoundLogger,
        cache_logger_on_first_use=True,
    )

    formatter = structlog.stdlib.ProcessorFormatter(
        processor=renderer,
        foreign_pre_chain=[
            structlog.stdlib.add_log_level,
            structlog.stdlib.add_logger_name,
            structlog.processors.TimeStamper(fmt="iso"),
        ],
    )

    root_logger = logging.getLogger()
    # Remove all existing handlers to prevent duplicates
    root_logger.handlers.clear()

    handler = logging.StreamHandler()
    handler.setFormatter(formatter)
    root_logger.addHandler(handler)
    root_logger.setLevel(log_level)


def configure_third_party_loggers() -> None:
    """Configure logging levels for third-party libraries to reduce noise."""
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)
    logging.getLogger("urllib3").setLevel(logging.WARNING)
    logging.getLogger("chromadb").setLevel(logging.WARNING)
    logging.getLogger("langsmith").setLevel(logging.WARNING)

    # Called before alembic is imported, so it will inherit our structlog configuration
    alembic_logger = logging.getLogger("alembic")
    alembic_logger.handlers.clear()
    alembic_logger.propagate = True
    alembic_logger.setLevel(logging.INFO)


def setup_logging(level: int = logging.DEBUG) -> None:
    """Setup structlog for the application.

    Environment Variables:
        LOG_JSON: Set to "1" to enable JSON output (production)
        LOG_LEVEL: Set log level (DEBUG, INFO, WARNING, ERROR, CRITICAL)

    Args:
        level: The default logging level (default: logging.DEBUG)
    """
    use_json = os.getenv("LOG_JSON", "0") == "1"

    # Use env var if set, otherwise use parameter as fallback
    log_level_env = os.getenv("LOG_LEVEL")
    if log_level_env:
        log_level_str = log_level_env.upper()
        log_level = getattr(logging, log_level_str, level)
    else:
        log_level = level
        log_level_str = logging.getLevelName(level)

    configure_structlog(log_level=log_level, use_json=use_json)
    configure_third_party_loggers()

    mode = "JSON" if use_json else "console"
    logging.getLogger(__name__).info(
        "Structlog configured - mode: %s, level: %s",
        mode,
        log_level_str,
    )


def get_logger(name: str | None = None) -> structlog.stdlib.BoundLogger:
    """Get a structlog logger instance.

    Args:
        name: The name of the logger. If None, uses the caller's module name.

    Returns:
        A configured structlog BoundLogger instance.

    Example:
        logger = get_logger(__name__)
        logger.info("user_logged_in", user_id=str(user_id))
        logger.error("operation_failed", error=str(e))

        # Using bind for context
        log = logger.bind(thesis_id=str(thesis_id), user_id=str(user_id))
        log.info("processing_started")
        log.info("processing_completed", duration_ms=elapsed)
    """
    return cast("structlog.stdlib.BoundLogger", structlog.get_logger(name or __name__))
