from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Config(BaseSettings):
    """Application configuration using Pydantic for validation and environment variable loading."""

    model_config = SettingsConfigDict(env_file=".env", case_sensitive=False)

    # API and Model settings
    api_key: str = Field(validation_alias="API_KEY")
    chroma_host: str = Field(validation_alias="CHROMA_HOST")
    embedding_model: str = Field(validation_alias="EMBEDDING_MODEL")
    small_llm_model: str = Field(validation_alias="SMALL_LLM_MODEL")
    medium_llm_model: str = Field(validation_alias="MEDIUM_LLM_MODEL")
    large_llm_model: str = Field(validation_alias="LARGE_LLM_MODEL")

    # Database settings
    db_host: str = Field(validation_alias="DB_HOST")
    db_port: str = Field(validation_alias="DB_PORT")
    db_user: str = Field(validation_alias="DB_USER")
    db_password: str = Field(validation_alias="DB_PASSWORD")
    db_name: str = Field(validation_alias="DB_NAME")

    # JWT settings
    jwt_secret_key: str = Field(validation_alias="JWT_SECRET_KEY")
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 300
    refresh_token_expire_days: int = 7

    # Environment settings
    environment: str = Field(default="prod", validation_alias="ENVIRONMENT")
    # Supported values: "dev", "prod", "testing"

    # Summarization settings
    max_tokens: int = 3000  # Maximum tokens in conversation history before summarization
    max_summary_tokens: int = 300  # Maximum tokens for the summary
