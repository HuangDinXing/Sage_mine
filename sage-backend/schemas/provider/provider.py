from enum import Enum
from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_serializer
from pydantic.functional_serializers import SerializerFunctionWrapHandler
from pydantic_core import core_schema


class LLMProvider(str, Enum):
    GOOGLE = "google"
    OPENAI = "openai"
    OLLAMA = "ollama"

    @classmethod
    def from_string(cls, value: str) -> "LLMProvider":
        normalized = value.lower().strip()
        for provider in cls:
            if provider.value == normalized:
                return provider
        msg = f"Unknown provider: {value}. Supported: {[p.value for p in cls]}"
        raise ValueError(msg)


class ModelType(str, Enum):
    CHAT = "chat"


class ModelCapabilities(BaseModel):
    """Best-effort capability metadata for a chat model.

    None means unknown (no registry entry / provider metadata unavailable).
    """

    supports_vision: bool | None = None
    supports_tools: bool | None = None
    supports_reasoning: bool | None = None
    context_window: int | None = None
    max_output_tokens: int | None = None


class ModelInfo(BaseModel):
    name: str
    type: ModelType
    capabilities: ModelCapabilities | None = None


MASKED_CREDENTIAL = ""


class BaseProviderConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    provider: LLMProvider
    chat_model_large: str
    chat_model_small: str


class GoogleProviderConfig(BaseProviderConfig):
    provider: Literal[LLMProvider.GOOGLE] = LLMProvider.GOOGLE
    api_key: str

    @model_serializer(mode="wrap")
    def _serialize_model(
        self,
        serializer: SerializerFunctionWrapHandler,
        info: core_schema.SerializationInfo,
    ) -> Any:
        data = serializer(self)
        # Mask api_key in serialization (logs, API responses)
        if "api_key" in data and info.mode == "json":
            data["api_key"] = MASKED_CREDENTIAL

        return data


class OpenAIProviderConfig(BaseProviderConfig):
    provider: Literal[LLMProvider.OPENAI] = LLMProvider.OPENAI
    api_key: str

    @model_serializer(mode="wrap")
    def _serialize_model(
        self,
        serializer: SerializerFunctionWrapHandler,
        info: core_schema.SerializationInfo,
    ) -> Any:
        data = serializer(self)
        # Mask api_key in serialization (logs, API responses)
        if "api_key" in data and info.mode == "json":
            data["api_key"] = MASKED_CREDENTIAL
        return data


class OllamaProviderConfig(BaseProviderConfig):
    provider: Literal[LLMProvider.OLLAMA] = LLMProvider.OLLAMA
    endpoint: str


ProviderConfig = Annotated[
    GoogleProviderConfig | OpenAIProviderConfig | OllamaProviderConfig,
    Field(discriminator="provider"),
]
