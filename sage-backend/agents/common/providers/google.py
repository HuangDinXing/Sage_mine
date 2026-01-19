from langchain_core.embeddings import Embeddings
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_google_genai import ChatGoogleGenerativeAI, GoogleGenerativeAIEmbeddings
from pydantic import SecretStr

from agents.common.providers.base import BaseChatProvider, BaseEmbeddingProvider


class GoogleChatProvider(BaseChatProvider):
    def create(self) -> BaseChatModel:
        return ChatGoogleGenerativeAI(
            model=self._model,
            api_key=self._api_key,
            temperature=self._temperature,
        )


class GoogleEmbeddingProvider(BaseEmbeddingProvider):
    def create(self) -> Embeddings:
        return GoogleGenerativeAIEmbeddings(
            model=self._model,
            api_key=SecretStr(self._api_key) if self._api_key else None,
        )
