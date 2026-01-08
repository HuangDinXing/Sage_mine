"""FastAPI application entry point."""

import sys

from core import create_app

# Create app instance for testing and deployment
app = create_app()


if __name__ == "__main__":
    import asyncio

    import uvicorn

    from containers import ApplicationContainer
    from utils import logger
    from utils.logger import setup_logging

    async def run_migrations() -> bool:
        """
        Run database migrations before starting the server.

        Returns:
            True if migrations succeeded, False otherwise
        """
        container = ApplicationContainer()
        database = container.database()
        logger.info("Running pre-startup database migrations...")
        if not await database.migrate():
            logger.error("Database migration failed!")
            return False
        logger.info("Database migrations completed successfully.")
        await database.dispose()
        return True

    # Run migrations
    if not asyncio.run(run_migrations()):
        sys.exit(1)

    # Configure logging
    setup_logging()

    # Start server
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8000,
        proxy_headers=True,
        access_log=False,
    )
