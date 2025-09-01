import logging

from rich.logging import RichHandler

# Configure logging with Rich for enhanced visuals
logging.basicConfig(
    level=logging.INFO,
    format="%(message)s",  # Rich handles formatting
    handlers=[RichHandler(rich_tracebacks=True, show_time=False, show_level=True)],
)

# Get the module-level logger
logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)
logger.propagate = True
