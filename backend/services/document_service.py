import tempfile
from datetime import datetime
from typing import List

from chromadb import HttpClient
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_chroma import Chroma
from langchain_community.document_loaders import PyPDFLoader
from langchain_core.documents import Document
from langchain_core.messages import SystemMessage
from langchain_google_genai.embeddings import GoogleGenerativeAIEmbeddings

from exceptions import DocumentNotFoundError, DocumentUploadError
from models.base import DocumentMetadata, QueryState
from services.base_service import BaseService
from services.image_parser import ModelImageBlobParser


class DocumentService(BaseService):
    def __init__(self):
        super().__init__()
        self.client = HttpClient(host=self.config.CHROMA_HOST)

        embeddings = GoogleGenerativeAIEmbeddings(
            model=self.config.EMBEDDING_MODEL,
            google_api_key=self.config.API_KEY,
        )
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
            self._validate_file_size(content)

            self._validate_file_extension(filename)

            docs = await self.extract_documents_from_content(content, filename)

            all_splits = self.text_splitter.split_documents(docs)

            ids = self.vectorstore.add_documents(documents=all_splits)

            return DocumentMetadata(id=ids[0], filename=filename)
        except DocumentUploadError:
            raise
        except Exception as e:
            raise DocumentUploadError(
                f"Unexpected error during document upload: {str(e)}"
            )

    async def extract_documents_from_content(self, content, filename):
        """從檔案中中提取文字"""

        docs: List[Document] = []

        with tempfile.NamedTemporaryFile() as fp:
            fp.write(content)
            fp.seek(0)  # move the cursor to read the file

            loader = PyPDFLoader(
                file_path=fp.name,
                mode="page",
                extract_images=True,
                images_parser=ModelImageBlobParser(self.config),
            )

            print(f"--- Loading {filename} ---")
            try:  # Add try-except block here
                async for page in loader.alazy_load():
                    page.metadata["filename"] = (
                        f"{filename}_page_{page.metadata['page']}"
                    )
                    docs.append(page)
                    print(
                        f"{self._get_timestamp():%H:%M:%S} Extracted page {page.metadata['page']} from {filename}"
                    )
            except TypeError as e:
                # Catch the specific TypeError from Pillow/NumPy
                if "Cannot handle this data type" in str(e):
                    print(
                        f"--- Warning: Skipping image processing on a page in {filename} due to incompatible image data type: {e} ---"
                    )
                    # Fallback: Load without image extraction if image processing fails
                    print(
                        f"--- Retrying loading {filename} without image extraction ---"
                    )
                    fp.seek(0)  # Reset file pointer
                    loader_no_images = PyPDFLoader(
                        file_path=fp.name,
                        mode="page",
                        extract_images=False,  # Disable image extraction on retry
                    )
                    docs = []  # Reset docs list
                    async for page in loader_no_images.alazy_load():
                        page.metadata["filename"] = (
                            f"{filename}_page_{page.metadata['page']}"
                        )
                        docs.append(page)
                        print(
                            f"{self._get_timestamp():%H:%M:%S} Extracted page {page.metadata['page']} from {filename} (text only)"
                        )

                else:
                    # Re-raise other TypeErrors
                    raise e
            except Exception as e:
                # Catch other potential loading errors
                print(f"--- Error loading {filename}: {e} ---")
                # Depending on requirements, you might want to raise the error
                # or return partially processed docs, or an empty list.
                # Here, we'll re-raise to indicate a failure.
                raise DocumentUploadError(f"Failed to process PDF {filename}: {e}")

            print(f"--- Finished loading {filename} ---")

        return docs

    def _get_timestamp(self):
        return datetime.now()

    def _validate_file_extension(self, filename):
        """檢查文件類型"""

        if not any(
            filename.lower().endswith(ext) for ext in self.config.ALLOWED_EXTENSIONS
        ):
            raise DocumentUploadError(
                f"File type not supported. Allowed types: {self.config.ALLOWED_EXTENSIONS}"
            )

    def _validate_file_size(self, content: bytes):
        """檢查文件大小"""

        if len(content) > self.config.MAX_FILE_SIZE:
            raise DocumentUploadError(
                f"File size exceeds limit of {self.config.MAX_FILE_SIZE} bytes"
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

    def retrieve(self, state: QueryState) -> dict:  # Return type hint added for clarity
        """Retrieve information related to a query and preserve file_context."""

        # Ensure messages list is not empty before accessing the last element
        if not state.get("messages"):  # Use .get for safety
            print("Error: No messages found in state for retrieval.")
            # Return the state unchanged, including potentially existing file_context
            return state

        # Ensure the last message has content
        last_message = state["messages"][-1]
        if not hasattr(last_message, "content") or not last_message.content:
            print("Error: Last message has no content for retrieval.")
            return state  # Return unchanged state

        question = last_message.content

        print(
            f"--- Retrieving documents from ChromaDB for question: '{question[:50]}...' ---"
        )
        retrieved_docs = self.vectorstore.similarity_search(query=question)
        print(f"--- Retrieved {len(retrieved_docs)} chunks from ChromaDB ---")

        # Format
        docs_content = self.format_documents(retrieved_docs)

        # Append the context as a new SystemMessage
        updated_messages = state["messages"] + [
            SystemMessage(content=docs_content, name="retrieved_context")
        ]

        return {
            "messages": updated_messages,
            "file_context": state.get("file_context"),
        }

    def format_documents(self, docs: List[Document]) -> str:
        """Format the retrieved documents into a string."""

        return "\n\n".join(doc.page_content for doc in docs)

    async def clear_documents(self):
        """清除所有文件"""
        ids = self.vectorstore.get()["ids"]

        if not ids:
            print("No documents to delete.")
            return

        self.vectorstore.delete(ids=ids)
