from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.exceptions import HTTPException, RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from containers import ApplicationContainer
from db_config import cleanup_database_connections, run_alembic_migrations
from exceptions import (
    general_exception_handler,
    http_exception_handler,
    validation_exception_handler,
)
from routers import auth_router, conversation_router, image_router, thesis_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    print("Running database migrations...")
    migration_success = run_alembic_migrations()
    if not migration_success:
        print("Database migration failed! Application may not work correctly.")
    else:
        print("Database migrations completed successfully.")

    print("Initializing dependency injection container...")
    # 創建並初始化 DI 容器
    container = ApplicationContainer()

    # 將容器設置到應用程式狀態中，供路由使用
    app.container = container

    # Wire the container to enable dependency injection
    container.wire(
        modules=[
            "routers.thesis_router",
            "routers.conversation_router",
            "routers.auth_router",
            "routers.image_router",
        ]
    )

    print("Dependency injection container initialized successfully.")

    yield

    print("Shutting down...")

    # 關閉可能存在的服務連線池
    try:
        chatbot_agent = container.chatbot_agent()
        if hasattr(chatbot_agent, "close_pool"):
            print("Closing ChatbotAgent connection pool...")
            chatbot_agent.close_pool()
    except Exception as e:
        print(f"Error closing ChatbotAgent connection pool: {e}")

    # 等待連線正確關閉
    try:
        import asyncio

        await asyncio.sleep(0.1)  # Brief delay to allow connections to close
    except Exception as e:
        print(f"Error during shutdown delay: {e}")

    # 清理共享的 SQLAlchemy engine
    cleanup_success = await cleanup_database_connections()
    if not cleanup_success:
        print("Warning: Database cleanup encountered errors.")

    print("Shutdown completed.")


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
