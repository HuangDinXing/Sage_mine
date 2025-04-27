from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from routers import document_router, rag_router
from services.document_service import DocumentService
from services.rag_service import RAGService


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: Create the singleton instance and store it
    print("Starting up: Creating RAGService instance...")
    app.state.rag_service = RAGService()
    app.state.document_service = DocumentService()
    yield
    # Shutdown: Clean up resources if needed
    print("Shutting down...")
    # You might add cleanup logic for rag_service if necessary


app = FastAPI(
    title="Ask My Thesis API Service",
    description="A REST API service for Ask My Thesis",
    version="1.0.0",
    lifespan=lifespan,
)

# 設定允許的來源 (origins)
# 在開發環境中，可以使用 ["*"] 允許所有來源
# 在生產環境中，建議明確指定允許的來源，例如 ["http://localhost:3000", "https://your-frontend.com"]
origins = [
    "*",  # 允許所有來源，請根據你的需求調整
]

# 加入 CORSMiddleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,  # 設定允許的來源
    allow_credentials=True,  # 是否允許 cookies
    allow_methods=["*"],  # 允許所有 HTTP 方法
    allow_headers=["*"],  # 允許所有 HTTP 標頭
)

# Include routers
api_prefix = "/api"
app.include_router(document_router.router, prefix=api_prefix)
app.include_router(rag_router.router, prefix=api_prefix)

if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)
