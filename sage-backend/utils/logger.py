import logging
import os
from typing import Optional

from rich.logging import RichHandler

# Disable gRPC verbose logging
os.environ["GRPC_VERBOSITY"] = "NONE"


def _is_logging_configured() -> bool:
    """Check if logging has been configured by checking for RichHandler."""
    root_logger = logging.getLogger()
    return any(isinstance(h, RichHandler) for h in root_logger.handlers)


def setup_logging(level: int = logging.DEBUG) -> None:
    """Setup unified logging configuration for the entire application.

    This function configures the root logger with RichHandler to ensure
    all loggers (including third-party libraries) inherit the same configuration.

    Args:
        level: The logging level to set (default: logging.DEBUG)
    """
    if _is_logging_configured():
        return

    # Get root logger and clear any existing handlers
    root_logger = logging.getLogger()
    root_logger.handlers.clear()

    # Configure root logger with RichHandler
    rich_handler = RichHandler(
        rich_tracebacks=True,
        show_time=False,
        show_level=True,
        show_path=True,
        markup=True,
    )
    rich_handler.setFormatter(logging.Formatter("%(message)s"))

    root_logger.addHandler(rich_handler)
    root_logger.setLevel(level)

    # Configure third-party loggers
    configure_third_party_loggers()


def configure_third_party_loggers() -> None:
    """Configure logging levels for third-party libraries.

    This ensures third-party loggers inherit the RichHandler from root logger
    while setting appropriate log levels to reduce noise.
    """
    # Suppress verbose logging from HTTP clients
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)
    logging.getLogger("urllib3").setLevel(logging.WARNING)

    # Suppress verbose logging from database clients
    logging.getLogger("chromadb").setLevel(logging.WARNING)


def get_logger(name: str | None = None) -> logging.Logger:
    """Get a logger instance with the specified name.

    Args:
        name: The name of the logger. If None, returns the logger for the caller's module.

    Returns:
        A configured logger instance.
    """
    # Ensure logging is configured before returning a logger
    if not _is_logging_configured():
        setup_logging()

    return logging.getLogger(name or __name__)


# Initialize logging on module import
setup_logging()

# Get the module-level logger
logger = get_logger(__name__)
