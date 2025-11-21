import logging
import os

from rich.logging import RichHandler

# Disable gRPC verbose logging
os.environ["GRPC_VERBOSITY"] = "NONE"

# Determine log level from environment
log_level_str = os.environ.get("LOG_LEVEL", "INFO").upper()
log_level = getattr(logging, log_level_str, logging.INFO)

# Configure logging with Rich for enhanced visuals
logging.basicConfig(
    level=log_level,
    format="%(message)s",
    handlers=[
        RichHandler(
            rich_tracebacks=True,
            show_time=False,
            show_level=True,
            show_path=True,
            markup=True,
        ),
    ],
)

# Disable httpx and chromadb client logging
logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("chromadb").setLevel(logging.WARNING)
logging.getLogger("httpcore").setLevel(logging.WARNING)

# Get the module-level logger
logger = logging.getLogger(__name__)
logger.setLevel(log_level)
logger.propagate = True
