from enum import Enum
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field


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


class BaseProviderConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    provider: LLMProvider
    chat_model: str
    embedding_model: str


class GoogleProviderConfig(BaseProviderConfig):
    provider: Literal[LLMProvider.GOOGLE] = LLMProvider.GOOGLE
    api_key: str


class OpenAIProviderConfig(BaseProviderConfig):
    provider: Literal[LLMProvider.OPENAI] = LLMProvider.OPENAI
    api_key: str


class OllamaProviderConfig(BaseProviderConfig):
    provider: Literal[LLMProvider.OLLAMA] = LLMProvider.OLLAMA
    endpoint: str


ProviderConfig = Annotated[
    GoogleProviderConfig | OpenAIProviderConfig | OllamaProviderConfig,
    Field(discriminator="provider"),
]
