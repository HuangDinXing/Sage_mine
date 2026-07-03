from abc import ABC, abstractmethod

from langchain_core.language_models.chat_models import BaseChatModel

from agents.common.providers.settings import ChatModelSettings


class BaseChatProvider(ABC):
    def __init__(self, model: str, settings: ChatModelSettings) -> None:
        self._model = model
        self._settings = settings

    @property
    def model_name(self) -> str:
        return self._model

    @abstractmethod
    def create(self) -> BaseChatModel:
        raise NotImplementedError
