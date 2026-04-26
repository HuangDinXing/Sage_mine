"""FastAPI application entry point."""

from core.app_factory import create_app
from utils.logging_config import setup_logging
from utils.tracing_config import setup_tracing

setup_tracing()
setup_logging()


app = create_app()


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8000,
        proxy_headers=True,
        access_log=False,
        log_config=None,
    )
