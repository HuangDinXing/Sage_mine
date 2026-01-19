from langchain_core.embeddings import Embeddings
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_openai import ChatOpenAI, OpenAIEmbeddings

from agents.common.providers.base import BaseChatProvider, BaseEmbeddingProvider


class OpenAIChatProvider(BaseChatProvider):
    def create(self) -> BaseChatModel:
        return ChatOpenAI(
            model=self._model,
            api_key=self._api_key,
            temperature=self._temperature,
        )


class OpenAIEmbeddingProvider(BaseEmbeddingProvider):
    def create(self) -> Embeddings:
        return OpenAIEmbeddings(
            model=self._model,
            api_key=self._api_key,
        )
