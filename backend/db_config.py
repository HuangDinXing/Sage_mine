import subprocess
import sys
from collections.abc import AsyncGenerator
from pathlib import Path

from sqlalchemy.engine import URL
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker

from config.config import get_config

config = get_config()

# Async DATABASE_URL for SQLAlchemy async operations
DATABASE_URL = URL.create(
    drivername="postgresql+psycopg",
    username=config.DB_USER,
    password=config.DB_PASSWORD,
    host=config.DB_HOST,
    port=config.DB_PORT,
    database=config.DB_NAME,
)

# Sync DATABASE_URL for Alembic migrations (using sync driver)
ALEMBIC_DATABASE_URL = URL.create(
    drivername="postgresql+psycopg2",
    username=config.DB_USER,
    password=config.DB_PASSWORD,
    host=config.DB_HOST,
    port=config.DB_PORT,
    database=config.DB_NAME,
)

DATABASE_DSN = f"dbname={config.DB_NAME} user={config.DB_USER} password={config.DB_PASSWORD} host={config.DB_HOST} port={config.DB_PORT}"

CONNECT_ARGS = {"prepare_threshold": 0, "autocommit": True}

# Configure async engine with connection pool settings
async_engine = create_async_engine(
    DATABASE_URL,
    # Connection pool settings
    pool_size=10,  # Number of connections to maintain
    max_overflow=20,  # Additional connections beyond pool_size
    pool_pre_ping=True,  # Validate connections before use
    pool_recycle=3600,  # Recycle connections after 1 hour
    pool_timeout=30,  # Timeout when getting connection from pool
    # Ensure proper connection cleanup
    echo=False,  # Set to True for SQL debugging
)

AsyncSessionFactory = sessionmaker(
    bind=async_engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=True,  # Ensure changes are flushed before queries
    autocommit=False,  # Explicit transaction control
)


async def get_db_session() -> AsyncGenerator[AsyncSession]:
    """
    Dependency to get database session with proper cleanup and auto-commit.
    Automatically commits on success and rolls back on exceptions.
    Ensures all connections are properly returned to the pool.
    """
    session: AsyncSession = AsyncSessionFactory()
    try:
        yield session
        # Auto-commit on successful completion
        await session.commit()
    except Exception as e:
        # Rollback on any exception
        await session.rollback()
        raise
    finally:
        # Always close the session to return connection to pool
        try:
            await session.close()
        except Exception as e:
            print(f"Warning: Error closing database session: {e}")


async def cleanup_database_connections():
    """
    Cleanup function to ensure all database connections are properly closed.
    Should be called during application shutdown.
    """
    global async_engine

    if async_engine:
        try:
            # Close all connections in the pool
            await async_engine.dispose()
            print("Database connections cleaned up successfully.")
            return True
        except Exception as e:
            print(f"Error during database cleanup: {e}")
            return False
    return True


def run_alembic_migrations():
    """Run Alembic migrations to upgrade database to the latest version."""
    try:
        # Get the current directory path
        current_dir = Path(__file__).parent

        # Run alembic upgrade head command
        result = subprocess.run(
            [sys.executable, "-m", "alembic", "upgrade", "head"],
            cwd=current_dir,
            capture_output=True,
            text=True,
            check=True,
        )

        print("Alembic migration completed successfully:")
        print(result.stdout)

        return True
    except subprocess.CalledProcessError as e:
        print(f"Alembic migration failed with error: {e}")
        print(f"Error output: {e.stderr}")
        return False
    except Exception as e:
        print(f"Unexpected error during migration: {e}")
        return False


def generate_alembic_migration(message: str = "Auto-generated migration"):
    """Generate a new Alembic migration file based on model changes."""
    try:
        current_dir = Path(__file__).parent

        result = subprocess.run(
            [
                sys.executable,
                "-m",
                "alembic",
                "revision",
                "--autogenerate",
                "-m",
                message,
            ],
            cwd=current_dir,
            capture_output=True,
            text=True,
            check=True,
        )

        print(f"New migration generated successfully: {message}")
        print(result.stdout)
        return True
    except subprocess.CalledProcessError as e:
        print(f"Failed to generate migration: {e}")
        print(f"Error output: {e.stderr}")
        return False
    except Exception as e:
        print(f"Unexpected error during migration generation: {e}")
        return False


def check_alembic_current_version():
    """Check the current Alembic version of the database."""
    try:
        current_dir = Path(__file__).parent

        result = subprocess.run(
            [sys.executable, "-m", "alembic", "current"],
            cwd=current_dir,
            capture_output=True,
            text=True,
            check=True,
        )

        print("Current Alembic version:")
        print(result.stdout)
        return result.stdout.strip()
    except subprocess.CalledProcessError as e:
        print(f"Failed to check current version: {e}")
        print(f"Error output: {e.stderr}")
        return None
    except Exception as e:
        print(f"Unexpected error checking version: {e}")
        return None
