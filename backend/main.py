from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.exceptions import HTTPException, RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from agents.agent import Chatbot
from agents.extractor.thesis_extractor import ThesisExtractor
from db_config import async_engine, run_alembic_migrations
from exceptions import (
    general_exception_handler,
    http_exception_handler,
    validation_exception_handler,
)
from routers import auth_router, conversation_router, image_router, thesis_router
from services.conversation_service import ConversationService
from services.file_service import FileService
from services.formatter.latex_formatter import LaTeXFormatter
from services.formatter.markdown_formatter import MarkdownFormatter
from services.image_service import ImageService
from services.image_uri_parser import ImageUriParser
from services.optimize_service import OptimizeService
from services.thesis_service import ThesisService
from services.upload_thesis_service import UploadThesisService


@asynccontextmanager
async def lifespan(app: FastAPI):
    print("Running database migrations...")
    migration_success = run_alembic_migrations()
    if not migration_success:
        print("Database migration failed! Application may not work correctly.")
    else:
        print("Database migrations completed successfully.")

    print("Starting up: Creating Service instances...")
    app.state.conversation_service = ConversationService()
    app.state.thesis_service = ThesisService()
    app.state.optimize_service = OptimizeService()
    app.state.image_service = ImageService()
    app.state.file_service = FileService()
    app.state.markdown_formatter = MarkdownFormatter()
    app.state.latex_formatter = LaTeXFormatter()
    app.state.image_extractor = ImageUriParser(file_service=app.state.file_service)
    app.state.chatbot_agent = Chatbot()
    app.state.thesis_extractor = ThesisExtractor()
    app.state.upload_thesis_service = UploadThesisService(
        thesis_service=app.state.thesis_service,
        image_uri_parser=app.state.image_extractor,
        markdown_formatter=app.state.markdown_formatter,
        latex_formatter=app.state.latex_formatter,
        thesis_extractor=app.state.thesis_extractor,
    )

    yield

    print("Shutting down...")
    if hasattr(app.state, "chatbot_agent") and hasattr(
        app.state.chatbot_agent, "close_pool"
    ):
        print("Closing ChatbotAgent connection pool...")
        app.state.chatbot_agent.close_pool()

    # Dispose the shared SQLAlchemy engine
    if async_engine:
        await async_engine.dispose()
        print("SQLAlchemy engine disposed.")


app = FastAPI(
    title="Ask My Thesis API Service",
    description="A REST API service for Ask My Thesis",
    version="1.0.0",
    lifespan=lifespan,
)

# 註冊異常處理器
app.add_exception_handler(HTTPException, http_exception_handler)
app.add_exception_handler(RequestValidationError, validation_exception_handler)
app.add_exception_handler(Exception, general_exception_handler)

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
app.include_router(conversation_router.router, prefix=api_prefix)
app.include_router(thesis_router.router, prefix=api_prefix)
app.include_router(auth_router.router, prefix=api_prefix)
app.include_router(image_router.router, prefix=api_prefix)

# Mount static files for serving uploaded images
app.mount("/api/files", StaticFiles(directory="/app/files"), name="files")

if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000, log_level="debug")
