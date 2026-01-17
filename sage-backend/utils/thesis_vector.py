import asyncio
from typing import ClassVar
from uuid import UUID

from chromadb import HttpClient
from chromadb.config import Settings
from langchain_chroma import Chroma
from langchain_classic.retrievers import EnsembleRetriever
from langchain_core.documents import Document
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_text_splitters import MarkdownHeaderTextSplitter
from pydantic import SecretStr

from models.thesis.thesis import ThesisResponse
from utils import Config
from utils.logging_config import get_logger

logger = get_logger(__name__)


class ThesisVector:
    HEADERS_TO_SPLIT_ON: ClassVar[list[tuple[str, str]]] = [
        ("#", "Header 1"),
        ("##", "Header 2"),
        ("###", "Header 3"),
        ("####", "Header 4"),
    ]

    def __init__(self, config: Config, api_key: str | None = None):
        """
        Initialize ThesisVector with configuration and optional API key.

        Args:
            config: Application configuration
            api_key: User's API key. If None, uses config.api_key (for testing/system use)
        """
        self.config = config

        # Use provided api_key if available, otherwise fall back to system key
        # This maintains backward compatibility for testing environment
        effective_api_key = api_key if api_key is not None else config.api_key

        embeddings = GoogleGenerativeAIEmbeddings(
            model="models/gemini-embedding-001",
            api_key=SecretStr(effective_api_key),
        )

        collection_name = self._get_collection_name(config.environment)

        logger.debug(
            "thesis_vector_initialized",
            collection=collection_name,
            environment=config.environment,
        )

        self.__vector_store = Chroma(
            collection_name=collection_name,
            embedding_function=embeddings,
            client=HttpClient(
                host=config.chroma_host,
                settings=Settings(anonymized_telemetry=False),
            ),
        )

    def _get_collection_name(self, environment: str) -> str:
        """Get collection name based on environment."""
        environment_collections = {
            "dev": "thesis_dev",
            "prod": "thesis",
            "testing": "thesis_testing",
        }
        return environment_collections.get(environment, "thesis")

    def __split_thesis(self, thesis: ThesisResponse) -> list[Document]:
        markdown_splitter = MarkdownHeaderTextSplitter(
            headers_to_split_on=self.HEADERS_TO_SPLIT_ON,
            strip_headers=False,
        )

        content = thesis.content or ""
        splited_thesis = markdown_splitter.split_text(content)

        thesis_id = str(thesis.id)
        for chunk in splited_thesis:
            chunk.metadata.update({"thesis_id": thesis_id})

        return splited_thesis

    async def add_thesis(self, thesis: ThesisResponse) -> None:
        chunks = self.__split_thesis(thesis)

        if not chunks:
            return

        await self.delete_thesis(thesis_id=thesis.id)

        logger.debug(
            "thesis_vector_adding_thesis",
            thesis_id=str(thesis.id),
            chunks_count=len(chunks),
            environment=self.config.environment,
        )

        await self.__vector_store.aadd_documents(chunks)

    async def delete_thesis(self, thesis_id: UUID) -> None:
        ids: list[str] = self.__vector_store.get(
            where={"thesis_id": str(thesis_id)},
        ).get("ids", [])

        logger.debug(
            "thesis_vector_deleting_thesis",
            thesis_id=str(thesis_id),
            chunks_count=len(ids),
            environment=self.config.environment,
        )

        if ids:
            await self.__vector_store.adelete(ids=ids)

    async def search(
        self,
        queries: list[str],
        thesis_id: str,
        k: int = 4,
    ) -> list[Document]:
        if not queries:
            logger.warning("thesis_vector_no_queries")
            return []

        logger.debug(
            "thesis_vector_searching",
            thesis_id=thesis_id,
            environment=self.config.environment,
            queries_count=len(queries),
        )

        # Build filter - always filter by thesis_id
        filter_dict: dict[str, str | dict[str, str]] = {"thesis_id": thesis_id}

        if len(queries) == 1:
            return await self.__vector_store.asimilarity_search(
                queries[0],
                k=k,
                filter=filter_dict,
            )

        search_tasks = [
            self.__vector_store.asimilarity_search(
                q,
                k=k,
                filter=filter_dict,
            )
            for q in queries
        ]
        all_docs = await asyncio.gather(*search_tasks)

        ensemble = EnsembleRetriever(
            retrievers=[],  # Not used in weighted_reciprocal_rank
            weights=[1.0 / len(queries)] * len(queries),
            c=60,
        )

        fused_docs = ensemble.weighted_reciprocal_rank(all_docs)

        return fused_docs[:k]

    def reset(self) -> None:
        logger.debug(
            "thesis_vector_resetting",
            environment=self.config.environment,
        )

        self.__vector_store.delete_collection()
