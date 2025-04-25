from fastapi import FastAPI

from routers import document_router, rag_router

app = FastAPI(
    title="Ask My Thesis API Service",
    description="A REST API service for Ask My Thesis",
    version="1.0.0",
)

# Include routers
app.include_router(document_router.router)
app.include_router(rag_router.router)

if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)
