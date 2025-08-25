from typing import List

from langchain_core.documents import Document

from models.thesis import Thesis as PydanticThesis
from services.base_service import BaseService
from utils.thesis_vector import ThesisVector


class SelfRagRetriever(BaseService):
    def __init__(self, thesis_vector: ThesisVector):
        super().__init__()

        self.__thesis_vector = thesis_vector

    async def retrieve(self, query: str, thesis: PydanticThesis) -> List[Document]:
        return await self.__thesis_vector.search(query=query, thesis_id=str(thesis.id))
