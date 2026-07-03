from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Config(BaseSettings):
    """Application configuration using Pydantic for validation and environment variable loading."""

    model_config = SettingsConfigDict(env_file=".env", case_sensitive=False)

    # API and Model settings
    api_key: str = Field(default=..., validation_alias="API_KEY")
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

    # Environment settings
    # Supported values: "dev", "prod", "testing"
    environment: str = Field(default="prod", validation_alias="ENVIRONMENT")

    trusted_hosts: list[str] = Field(
        default=["*"],
        validation_alias="TRUSTED_HOSTS",
    )

    rule_analysis_timeout: int = Field(
        default=900,
        validation_alias="RULE_ANALYSIS_TIMEOUT",
    )

    # MinerU VLM converter (mineru-vlm / mineru-vlm-high conversion modes;
    # effort is fixed per mode: medium and high respectively).
    # Backends: hybrid-engine / vlm-engine run locally (GPU >= 8GB);
    # hybrid-http-client / vlm-http-client offload inference to server_url
    # (an OpenAI-compatible vLLM/SGLang/LMDeploy server).
    mineru_vlm_backend: str = Field(
        default="hybrid-engine",
        validation_alias="MINERU_VLM_BACKEND",
    )
    mineru_vlm_server_url: str | None = Field(
        default=None,
        validation_alias="MINERU_VLM_SERVER_URL",
    )

    # refchecker sidecar service (compose service `refchecker`); verifies
    # bibliography entries against scholarly databases. See
    # agents/tools/references/verify_references.py.
    refchecker_url: str = Field(
        default="http://refchecker:8000",
        validation_alias="REFCHECKER_URL",
    )
