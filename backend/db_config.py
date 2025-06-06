import subprocess
import sys
from pathlib import Path
from typing import AsyncGenerator

from sqlalchemy.engine import URL
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker

from config.config import get_config
from models.db import Base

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

async_engine = create_async_engine(DATABASE_URL)

AsyncSessionFactory = sessionmaker(
    bind=async_engine, class_=AsyncSession, expire_on_commit=False
)


async def get_db_session() -> AsyncGenerator[AsyncSession, None]:
    async with AsyncSessionFactory() as session:
        yield session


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
