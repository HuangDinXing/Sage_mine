import tempfile
from typing import List

from chromadb import HttpClient
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_chroma import Chroma
from langchain_community.document_loaders import PyPDFLoader
from langchain_core.documents import Document
from langchain_huggingface import HuggingFaceEmbeddings

from exceptions import DocumentNotFoundError, DocumentUploadError
from models import State
from models.base import DocumentMetadata
from services.base_service import BaseService


class DocumentService(BaseService):
    def __init__(self):
        super().__init__()
        self.client = HttpClient(
            host=self.config.chroma_host, port=self.config.chroma_port
        )

        embeddings = HuggingFaceEmbeddings(model_name=self.config.embedding_model)
        self.vectorstore = Chroma(
            client=self.client,
            collection_name="documents",
            embedding_function=embeddings,
        )

        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=1000, chunk_overlap=200
        )

    async def upload_document(self, content: bytes, filename: str) -> DocumentMetadata:
        """上傳文件到ChromaDB"""
        try:
            # 檢查文件大小
            max_size = 10 * 1024 * 1024  # 例如：10MB
            if len(content) > max_size:
                raise DocumentUploadError(
                    f"File size exceeds limit of {max_size} bytes"
                )

            # 檢查文件類型
            allowed_extensions = [".pdf"]
            if not any(filename.lower().endswith(ext) for ext in allowed_extensions):
                raise DocumentUploadError(
                    f"File type not supported. Allowed types: {allowed_extensions}"
                )

            docs: List[Document] = []
            with tempfile.NamedTemporaryFile() as fp:
                fp.write(content)
                fp.seek(0)  # move the cursor to read the file

                loader = PyPDFLoader(fp.name)
                loader.load()

                async for page in loader.alazy_load():
                    page.metadata["filename"] = filename
                    docs.append(page)

            all_splits = self.text_splitter.split_documents(docs)

            ids = self.vectorstore.add_documents(documents=all_splits)

            return DocumentMetadata(id=ids[0], filename=filename)
        except DocumentUploadError:
            raise
        except Exception as e:
            raise DocumentUploadError(
                f"Unexpected error during document upload: {str(e)}"
            )

    async def list_documents(self) -> List[DocumentMetadata]:
        """獲取所有文件列表"""
        data = self.vectorstore.get()
        documents: List[DocumentMetadata] = []

        for i in range(len(data["ids"])):
            metadata = data["metadatas"][i]
            doc = DocumentMetadata(
                id=data["ids"][i],
                filename=metadata["filename"],
            )
            documents.append(doc)

        return documents

    async def delete_document(self, document_id: str) -> bool:
        try:
            # 先檢查文件是否存在
            result = self.vectorstore.get(ids=[document_id])
            if not result["ids"]:
                raise DocumentNotFoundError(f"Document {document_id} not found")

            self.vectorstore.delete(ids=[document_id])
            return True
        except Exception as e:
            raise e

    def retrieve(self, state: State):
        retrieved_docs = self.vectorstore.similarity_search(state["question"])
        return {"context": retrieved_docs}
