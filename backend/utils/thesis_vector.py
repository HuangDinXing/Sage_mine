import asyncio
from typing import ClassVar, overload
from uuid import UUID

from chromadb import HttpClient
from langchain.retrievers import EnsembleRetriever
from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_text_splitters import MarkdownHeaderTextSplitter

from models.thesis.thesis import Thesis
from utils import Config, logger


class ThesisVector:
    COLLECTION_NAME: ClassVar[str] = "thesis"
    HEADERS_TO_SPLIT_ON: ClassVar[list[tuple[str, str]]] = [
        ("#", "Header 1"),
        ("##", "Header 2"),
        ("###", "Header 3"),
        ("####", "Header 4"),
    ]

    def __init__(self, config: Config):
        embeddings = GoogleGenerativeAIEmbeddings(
            model="models/gemini-embedding-001",
            google_api_key=config.api_key,
        )

        self.__vector_store = Chroma(
            collection_name=self.COLLECTION_NAME,
            embedding_function=embeddings,
            client=HttpClient(host=config.chroma_host),
        )

    def __split_thesis(self, thesis: Thesis) -> list[Document]:
        markdown_splitter = MarkdownHeaderTextSplitter(
            headers_to_split_on=self.HEADERS_TO_SPLIT_ON,
            strip_headers=False,
        )

        splited_thesis = markdown_splitter.split_text(thesis.content)

        thesis_id = str(thesis.id)
        for chunk in splited_thesis:
            chunk.metadata.update({"thesis_id": thesis_id})

        return splited_thesis

    async def add_thesis(self, thesis: Thesis) -> None:
        chunks = self.__split_thesis(thesis)

        logger.info(
            "Adding thesis %s with %d chunks to vector store",
            thesis.id,
            len(chunks),
        )

        if not chunks:
            return

        await self.delete_thesis(thesis_id=thesis.id)

        await self.__vector_store.aadd_documents(chunks)

    async def delete_thesis(self, thesis_id: UUID) -> None:
        ids: list[str] = self.__vector_store.get(
            where={"thesis_id": str(thesis_id)},
        ).get("ids", [])

        logger.info(
            "Deleting thesis %s with %d chunks from vector store",
            thesis_id,
            len(ids),
        )

        if ids:
            await self.__vector_store.adelete(ids=ids)

    @overload
    async def search(
        self,
        query: str,
        thesis_id: str,
        k: int = 4,
        scope: list[str] | None = None,
    ) -> list[Document]: ...

    @overload
    async def search(
        self,
        query: list[str],
        thesis_id: str,
        k: int = 4,
        scope: list[str] | None = None,
    ) -> list[Document]: ...

    async def search(
        self,
        query: str | list[str],
        thesis_id: str,
        k: int = 4,
        scope: list[str] | None = None,
    ) -> list[Document]:
        queries = [query] if isinstance(query, str) else query

        if not queries:
            return []

        # Build filter with scope if provided
        filter_dict: dict[str, str | dict] = {"thesis_id": thesis_id}

        if scope:
            # Use Chroma's $or operator to match any of the scope values
            # This will match documents where ANY of the header metadata contains the scope value
            scope_conditions = [
                {header_key: {"$eq": scope_value}}
                for scope_value in scope
                for header_key in ["Header 1", "Header 2", "Header 3", "Header 4"]
            ]

            filter_dict = {
                "$and": [
                    {"thesis_id": thesis_id},
                    {"$or": scope_conditions},
                ],
            }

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
