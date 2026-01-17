"""API Key Service for validating and retrieving user API keys."""

from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from models.db import UserConfig
from services.api_key_validator import APIKeyValidator
from utils import Config
from utils.logging_config import get_logger

logger = get_logger(__name__)


class APIKeyService:
    """Service for validating and retrieving user-specific or system API keys."""

    def __init__(
        self,
        config: Config,
        api_key_validator: APIKeyValidator,
    ):
        self._config = config
        self._api_key_validator = api_key_validator

    async def get_api_key_for_user(
        self,
        session: AsyncSession,
        user_id: UUID,
    ) -> str:
        """
        Get API key for a user.

        In testing environment, always return system API key.
        In production, fetch user's API key from database.

        Args:
            session: Database session
            user_id: User ID

        Returns:
            API key to use

        Raises:
            HTTPException: If user has no API key configured (non-testing environment)
        """
        # In testing environment, always use system API key
        if self._config.environment == "testing":
            logger.info("api_key_using_system_key", environment="testing")
            return self._config.api_key

        # In production/dev, fetch user's API key
        result = await session.execute(
            select(UserConfig).where(UserConfig.user_id == user_id),
        )
        config = result.scalar_one_or_none()

        if config is None or config.api_key is None:
            logger.warning("api_key_user_no_key_configured", user_id=str(user_id))
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Please configure your Gemini API key in settings before using AI features. "
                "You can update your API key at PUT /api/user-config endpoint.",
            )

        return config.api_key

    async def validate_and_get_api_key(
        self,
        session: AsyncSession,
        user_id: UUID,
    ) -> str:
        """
        Validate and get API key for a user.

        In testing environment, returns system key without validation.
        In production, validates user's API key before returning.

        Args:
            session: Database session
            user_id: User ID

        Returns:
            Validated API key

        Raises:
            HTTPException: If user has no API key or API key is invalid
        """
        # Skip validation in testing environment
        if self._config.environment == "testing":
            return self._config.api_key

        # Get user's API key
        result = await session.execute(
            select(UserConfig).where(UserConfig.user_id == user_id),
        )
        config = result.scalar_one_or_none()

        if config is None or config.api_key is None:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Please configure your Gemini API key in settings before using AI features. "
                "You can update your API key at PUT /api/user-config endpoint.",
            )

        # Validate API key
        is_valid = await self._api_key_validator.validate_api_key(config.api_key)
        if not is_valid:
            logger.error("api_key_invalid_for_user", user_id=str(user_id))
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Your API key is invalid or has insufficient permissions. "
                "Please update your API key in settings.",
            )

        return config.api_key
