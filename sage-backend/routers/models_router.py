from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field, model_validator

from agents.common.providers.factory import ModelFactory
from dependencies.auth import CurrentUser
from models.base import APIResponse
from models.provider.provider import LLMProvider

router = APIRouter(prefix="/models", tags=["models"])


class ListModelsRequest(BaseModel):
    provider: LLMProvider = Field(..., description="LLM provider")
    api_key: str | None = Field(
        None,
        description="API key (required for OpenAI and Google)",
    )
    base_url: str | None = Field(
        None,
        description="Base URL (required for Ollama)",
    )

    @model_validator(mode="after")
    def validate_provider_params(self) -> "ListModelsRequest":
        if (
            self.provider in (LLMProvider.OPENAI, LLMProvider.GOOGLE)
            and not self.api_key
        ):
            msg = f"api_key is required for {self.provider.value} provider"
            raise ValueError(msg)

        if self.provider == LLMProvider.OLLAMA and not self.base_url:
            msg = f"base_url is required for {self.provider.value} provider"
            raise ValueError(msg)

        return self


@router.post(
    "/list",
    response_model=APIResponse[list[str]],
    status_code=status.HTTP_200_OK,
)
async def list_models(
    request: ListModelsRequest,
    _current_user: CurrentUser,
) -> APIResponse[list[str]]:
    """
    List available models for the specified provider.

    **Example requests:**

    OpenAI:
    ```json
    {
        "provider": "openai",
        "api_key": "sk-..."
    }
    ```

    Google:
    ```json
    {
        "provider": "google",
        "api_key": "AIza..."
    }
    ```

    Ollama:
    ```json
    {
        "provider": "ollama",
        "base_url": "http://localhost:11434"
    }
    ```
    """
    try:
        model_names = await ModelFactory.list_models(
            provider=request.provider,
            api_key=request.api_key,
            base_url=request.base_url,
        )

        return APIResponse.success(
            message="Models retrieved successfully",
            data=model_names,
        )

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to list models: {e}",
        ) from e
