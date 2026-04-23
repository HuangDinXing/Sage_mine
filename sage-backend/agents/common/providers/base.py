from abc import ABC, abstractmethod
from typing import Any

from langchain_core.embeddings import Embeddings
from langchain_core.language_models.chat_models import BaseChatModel

from schemas.provider.provider import ModelInfo


class BaseChatProvider(ABC):
    def __init__(self, model: str, **kwargs: object) -> None:
        self._model = model
        self._config = kwargs

    @property
    def model_name(self) -> str:
        return self._model

    @abstractmethod
    def create(self) -> BaseChatModel:
        raise NotImplementedError

    @staticmethod
    @abstractmethod
    async def list_models(**kwargs: Any) -> list[ModelInfo]:
        raise NotImplementedError


class BaseEmbeddingProvider(ABC):
    def __init__(self, model: str, **kwargs: object) -> None:
        self._model = model
        self._config = kwargs

    @property
    def model_name(self) -> str:
        return self._model

    @abstractmethod
    def create(self) -> Embeddings:
        raise NotImplementedError

    @staticmethod
    @abstractmethod
    async def list_models(**kwargs: Any) -> list[ModelInfo]:
        raise NotImplementedError
