from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Config(BaseSettings):
    """Application configuration using Pydantic for validation and environment variable loading."""

    model_config = SettingsConfigDict(env_file=".env", case_sensitive=False)

    # API and Model settings
    api_key: str = Field(default=..., validation_alias="API_KEY")
    chroma_host: str = Field(default=..., validation_alias="CHROMA_HOST")
    embedding_model: str = Field(default=..., validation_alias="EMBEDDING_MODEL")
    small_llm_model: str = Field(default=..., validation_alias="SMALL_LLM_MODEL")
    medium_llm_model: str = Field(default=..., validation_alias="MEDIUM_LLM_MODEL")
    large_llm_model: str = Field(default=..., validation_alias="LARGE_LLM_MODEL")

    # Database settings
    db_host: str = Field(default=..., validation_alias="DB_HOST")
    db_port: str = Field(default=..., validation_alias="DB_PORT")
    db_user: str = Field(default=..., validation_alias="DB_USER")
    db_password: str = Field(default=..., validation_alias="DB_PASSWORD")
    db_name: str = Field(default=..., validation_alias="DB_NAME")

    # JWT settings
    jwt_secret_key: str = Field(default=..., validation_alias="JWT_SECRET_KEY")
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 300
    refresh_token_expire_days: int = 7

    # Google API key (used by Marker conversion backend)
    google_api_key: str = Field(default="", validation_alias="GOOGLE_API_KEY")

    # File conversion backend
    # Supported values: "docling", "marker"
    conversion_mode: str = Field(default="docling", validation_alias="CONVERSION_MODE")

    # Environment settings
    # Supported values: "dev", "prod", "testing"
    environment: str = Field(default="prod", validation_alias="ENVIRONMENT")

    trusted_hosts: list[str] = Field(
        default=["*"],
        validation_alias="TRUSTED_HOSTS",
    )
