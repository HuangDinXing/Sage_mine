from typing import Annotated
from uuid import UUID

from dependency_injector.wiring import Provide, inject
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from agents.common.providers.factory import ModelFactory
from containers import ApplicationContainer
from dependencies.auth import CurrentUser
from dependencies.database import get_db_session_dependency
from models.base import APIResponse
from models.provider.provider import (
    GoogleProviderConfig,
    LLMProvider,
    ModelInfo,
    OllamaProviderConfig,
    OpenAIProviderConfig,
)
from services.user_config_service import UserConfigService
from utils.logging_config import get_logger

logger = get_logger(__name__)

router = APIRouter(prefix="/models", tags=["models"])


class ListModelsRequest(BaseModel):
    provider: LLMProvider = Field(..., description="LLM provider")
    api_key: str | None = Field(
        None,
        description="API key (optional if already configured in user config)",
    )
    endpoint: str | None = Field(
        None,
        description="Endpoint (optional if already configured in user config)",
    )


async def _resolve_credentials(
    request: ListModelsRequest,
    user_id: UUID,
    session: AsyncSession,
    service: UserConfigService,
) -> tuple[str | None, str | None]:
    """Resolve API key and endpoint from request or user config."""
    api_key = request.api_key
    endpoint = request.endpoint

    # If not provided in request, try to get from user config
    if not api_key and not endpoint:
        user_config = await service.get_or_create_config(session, user_id)

        if user_config.provider_config is None:
            raise HTTPException(
                status_code=400,
                detail="No provider configuration found. Please provide credentials or configure your provider settings first.",
            )

        if user_config.provider_config.provider != request.provider:
            raise HTTPException(
                status_code=400,
                detail=f"Your saved provider is {user_config.provider_config.provider.value}, but you requested {request.provider.value}. Please provide credentials or update your configuration.",
            )

        # Extract credentials from config
        if isinstance(
            user_config.provider_config,
            (GoogleProviderConfig, OpenAIProviderConfig),
        ):
            api_key = user_config.provider_config.api_key
        elif isinstance(user_config.provider_config, OllamaProviderConfig):
            endpoint = user_config.provider_config.endpoint

    # Validate we have required credentials
    if request.provider in (LLMProvider.OPENAI, LLMProvider.GOOGLE) and not api_key:
        raise HTTPException(
            status_code=400,
            detail=f"api_key is required for {request.provider.value}",
        )

    if request.provider == LLMProvider.OLLAMA and not endpoint:
        raise HTTPException(
            status_code=400,
            detail=f"endpoint is required for {request.provider.value}",
        )

    return api_key, endpoint


@router.post(
    "/list/",
    response_model=APIResponse[list[ModelInfo]],
    status_code=status.HTTP_200_OK,
)
@inject
async def list_models(
    request: ListModelsRequest,
    current_user: CurrentUser,
    session: Annotated[AsyncSession, Depends(get_db_session_dependency)],
    service: Annotated[
        UserConfigService,
        Depends(Provide[ApplicationContainer.user_config_service]),
    ],
) -> APIResponse[list[ModelInfo]]:
    """
    List available models for the specified provider.

    Returns both chat and embedding models with type classification.

    If api_key or endpoint are not provided in the request, they will be retrieved
    from the user's saved provider configuration.

    **Example requests:**

    OpenAI (first time):
    ```json
    {"provider": "openai", "api_key": "sk-..."}
    ```

    OpenAI (using saved config):
    ```json
    {"provider": "openai"}
    ```

    Ollama:
    ```json
    {"provider": "ollama", "endpoint": "http://localhost:11434"}
    ```
    """
    try:
        api_key, endpoint = await _resolve_credentials(
            request,
            current_user.id,
            session,
            service,
        )

        model_names = await ModelFactory.list_models(
            provider=request.provider,
            api_key=api_key,
            endpoint=endpoint,
        )

        return APIResponse.success(
            message="Models retrieved successfully",
            data=model_names,
        )

    except HTTPException:
        # Re-raise HTTP exceptions (from _resolve_credentials)
        raise
    except ValueError as e:
        # Provider-specific errors (from provider classes)
        raise HTTPException(status_code=400, detail=str(e)) from e
    except Exception as e:
        # Unexpected errors - log but return generic message
        logger.exception("unexpected_error_listing_models", error=str(e))
        raise HTTPException(
            status_code=500,
            detail="An unexpected error occurred while listing models. Please try again later.",
        ) from e
