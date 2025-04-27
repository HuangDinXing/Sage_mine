from functools import lru_cache
from os import getenv


class Config:
    def __init__(self):
        self.API_KEY = getenv("API_KEY")
        self.CHROMA_HOST = getenv("CHROMA_HOST")
        self.EMBEDDING_MODEL = getenv("EMBEDDING_MODEL")
        self.LLM_MODEL = getenv("LLM_MODEL")
        self.IMAGE_MODEL = getenv("IMAGE_MODEL")
        self.MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB
        self.ALLOWED_EXTENSIONS = [".pdf"]


@lru_cache()
def get_config() -> Config:
    return Config()
