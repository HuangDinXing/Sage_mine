from typing import List
from uuid import UUID

from chromadb import HttpClient
from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_core.vectorstores import VectorStoreRetriever
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_text_splitters import MarkdownHeaderTextSplitter

from models.thesis.thesis import Thesis
from services.base_service import BaseService


class ThesisVector(BaseService):
    COLLECTION_NAME = "thesis"
    HEADERS_TO_SPLIT_ON = [
        ("#", "Header 1"),
        ("##", "Header 2"),
        ("###", "Header 3"),
    ]

    def __init__(self):
        super().__init__()
        embeddings = GoogleGenerativeAIEmbeddings(
            model="models/gemini-embedding-001", google_api_key=self.config.API_KEY
        )

        self.__vector_store = Chroma(
            collection_name=self.COLLECTION_NAME,
            embedding_function=embeddings,
            client=HttpClient(host=self.config.CHROMA_HOST),
        )

    def __split_thesis(self, thesis: Thesis) -> List[Document]:
        markdown_splitter = MarkdownHeaderTextSplitter(
            headers_to_split_on=self.HEADERS_TO_SPLIT_ON, strip_headers=False
        )

        splited_thesis = markdown_splitter.split_text(thesis.content)

        thesis_id = str(thesis.id)
        for chunk in splited_thesis:
            chunk.metadata.update({"thesis_id": thesis_id})

        return splited_thesis

    async def add_thesis(self, thesis: Thesis) -> None:
        chunks = self.__split_thesis(thesis)

        self.logger.info(
            f"Adding thesis {thesis.id} with {len(chunks)} chunks to vector store"
        )

        if not chunks:
            return

        await self.delete_thesis(thesis_id=thesis.id)

        await self.__vector_store.aadd_documents(chunks)

    async def delete_thesis(self, thesis_id: UUID) -> None:
        ids: List[str] = self.__vector_store.get(
            where={"thesis_id": str(thesis_id)}
        ).get("ids", [])

        self.logger.info(
            f"Deleting thesis {thesis_id} with {len(ids)} chunks from vector store"
        )

        if ids:
            await self.__vector_store.adelete(ids=ids)

    async def search(self, query: str, thesis_id: str, k: int = 4) -> List[Document]:
        return await self.__vector_store.asimilarity_search(
            query, k=k, filter={"thesis_id": thesis_id}
        )

    def as_retriever(self, thesis_id: str, k: int = 4) -> VectorStoreRetriever:
        return self.__vector_store.as_retriever(
            search_kwargs={"k": k, "filter": {"thesis_id": thesis_id}}
        )
