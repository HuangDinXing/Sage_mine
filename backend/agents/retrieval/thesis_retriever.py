from langchain_core.documents import Document

from utils.thesis_vector import ThesisVector


class ThesisRetriever:
    def __init__(self, thesis_vector: ThesisVector):
        self.__thesis_vector = thesis_vector

    async def ainvoke(self, query: str, thesis_id: str, k: int = 4) -> list[Document]:
        return await self.__thesis_vector.search(query=query, thesis_id=thesis_id, k=k)
