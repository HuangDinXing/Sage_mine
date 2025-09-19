from pydantic import Field
from pydantic_settings import BaseSettings


class Config(BaseSettings):
    """Application configuration using Pydantic for validation and environment variable loading."""

    # API and Model settings
    api_key: str = Field(env="API_KEY")  # type: ignore[call-overload]
    chroma_host: str = Field(env="CHROMA_HOST")  # type: ignore[call-overload]
    embedding_model: str = Field(env="EMBEDDING_MODEL")  # type: ignore[call-overload]
    small_llm_model: str = Field(env="SMALL_LLM_MODEL")  # type: ignore[call-overload]
    medium_llm_model: str = Field(env="MEDIUM_LLM_MODEL")  # type: ignore[call-overload]
    large_llm_model: str = Field(env="LARGE_LLM_MODEL")  # type: ignore[call-overload]

    # Database settings
    db_host: str = Field(env="DB_HOST")  # type: ignore[call-overload]
    db_port: str = Field(env="DB_PORT")  # type: ignore[call-overload]
    db_user: str = Field(env="DB_USER")  # type: ignore[call-overload]
    db_password: str = Field(env="DB_PASSWORD")  # type: ignore[call-overload]
    db_name: str = Field(env="DB_NAME")  # type: ignore[call-overload]

    # JWT settings
    jwt_secret_key: str = Field(env="JWT_SECRET_KEY")  # type: ignore[call-overload]
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 300
    refresh_token_expire_days: int = 7

    class Config:
        env_file = ".env"  # Optional: Load from .env file if present
        case_sensitive = False  # Allow case-insensitive env vars
