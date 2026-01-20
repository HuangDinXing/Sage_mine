from abc import ABC, abstractmethod

from langchain_core.embeddings import Embeddings
from langchain_core.language_models.chat_models import BaseChatModel


class BaseChatProvider(ABC):
    def __init__(
        self,
        model: str,
        api_key: str | None = None,
        temperature: float = 0.0,
        **kwargs: object,
    ) -> None:
        self._model = model
        self._api_key = api_key
        self._temperature = temperature
        self._extra_params = kwargs

    @property
    def model_name(self) -> str:
        return self._model

    @abstractmethod
    def create(self) -> BaseChatModel:
        raise NotImplementedError

    @staticmethod
    @abstractmethod
    async def list_models(**kwargs) -> list[str]:
        raise NotImplementedError


class BaseEmbeddingProvider(ABC):
    def __init__(
        self,
        model: str,
        api_key: str | None = None,
        **kwargs: object,
    ) -> None:
        self._model = model
        self._api_key = api_key
        self._extra_params = kwargs

    @property
    def model_name(self) -> str:
        return self._model

    @abstractmethod
    def create(self) -> Embeddings:
        raise NotImplementedError

    @staticmethod
    @abstractmethod
    async def list_models(**kwargs) -> list[str]:
        raise NotImplementedError
