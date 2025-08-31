from functools import lru_cache
from os import getenv


class Config:
    def _get_env_var(self, var_name: str) -> str:
        """Helper function to get environment variable and raise error if missing."""

        value = getenv(var_name)

        if not value:
            msg = f"Missing environment variable: {var_name}"
            raise RuntimeError(msg)

        return value

    def __init__(self):
        self.API_KEY = self._get_env_var("API_KEY")
        self.CHROMA_HOST = self._get_env_var("CHROMA_HOST")
        self.EMBEDDING_MODEL = self._get_env_var("EMBEDDING_MODEL")
        self.LLM_MODEL = self._get_env_var("LLM_MODEL")
        self.IMAGE_MODEL = self._get_env_var("IMAGE_MODEL")

        self.MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB
        self.ALLOWED_EXTENSIONS = [".pdf"]

        self.DB_HOST = self._get_env_var("DB_HOST")
        self.DB_PORT = self._get_env_var("DB_PORT")
        self.DB_USER = self._get_env_var("DB_USER")
        self.DB_PASSWORD = self._get_env_var("DB_PASSWORD")
        self.DB_NAME = self._get_env_var("DB_NAME")

        # JWT settings
        self.JWT_SECRET_KEY = getenv(
            "JWT_SECRET_KEY", "your-secret-key-change-in-production",
        )
        self.JWT_ALGORITHM = "HS256"
        self.ACCESS_TOKEN_EXPIRE_MINUTES = 300
        self.REFRESH_TOKEN_EXPIRE_DAYS = 7


@lru_cache
def get_config() -> Config:
    return Config()
