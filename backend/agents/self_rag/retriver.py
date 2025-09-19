from langchain_core.documents import Document

from models.thesis import Thesis as PydanticThesis
from utils.thesis_vector import ThesisVector


class SelfRagRetriever:
    def __init__(self, thesis_vector: ThesisVector):
        self.__thesis_vector = thesis_vector

    async def retrieve(self, query: str, thesis: PydanticThesis) -> list[Document]:
        return await self.__thesis_vector.search(query=query, thesis_id=str(thesis.id))
