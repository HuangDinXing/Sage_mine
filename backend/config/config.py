from functools import lru_cache
from os import getenv


class Config:
    def __init__(self):
        self.openai_api_key = getenv("OPENAI_API_KEY")
        self.chroma_host = getenv("CHROMA_HOST", "chroma")
        self.chroma_port = int(getenv("CHROMA_PORT", "8000"))
        self.embedding_model = "sentence-transformers/all-MiniLM-L6-v2"


@lru_cache()
def get_config() -> Config:
    return Config()
