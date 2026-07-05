from typing import Literal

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

    # Hang backstop for one rule analysis, not a loop guard: runaway agent
    # loops are bounded by recursion_limit (agent_builder), and 429 waits
    # from the rate-limit retry middleware legitimately consume this budget,
    # so it is sized generously.
    rule_analysis_timeout: int = Field(
        default=1800,
        validation_alias="RULE_ANALYSIS_TIMEOUT",
    )

    # Upper bound on concurrent rule checks per review run. The adaptive
    # rate limiter is the primary throttle; this only caps fan-out so one
    # review cannot monopolize the worker.
    review_max_concurrency: int = Field(
        default=8,
        validation_alias="REVIEW_MAX_CONCURRENCY",
    )

    # Chat model system defaults, consumed by ModelFactory.configure().
    # Users only pick provider/credentials/models; these knobs stay
    # system-level and are tunable via env without code changes.
    chat_small_timeout: int = Field(
        default=180,
        validation_alias="CHAT_SMALL_TIMEOUT",
    )
    chat_large_timeout: int = Field(
        default=300,
        validation_alias="CHAT_LARGE_TIMEOUT",
    )
    chat_max_retries: int = Field(
        default=1,
        validation_alias="CHAT_MAX_RETRIES",
    )
    chat_reasoning_level: Literal["minimal", "low", "medium", "high"] | None = Field(
        default="low",
        validation_alias="CHAT_REASONING_LEVEL",
    )
    chat_max_output_tokens: int | None = Field(
        default=65536,
        validation_alias="CHAT_MAX_OUTPUT_TOKENS",
    )
    google_chat_temperature: float = Field(
        default=1.0,
        validation_alias="GOOGLE_CHAT_TEMPERATURE",
    )
    openai_chat_temperature: float = Field(
        default=0.0,
        validation_alias="OPENAI_CHAT_TEMPERATURE",
    )
    ollama_chat_temperature: float = Field(
        default=0.0,
        validation_alias="OLLAMA_CHAT_TEMPERATURE",
    )
    # Context window requested from Ollama; without it Ollama's small default
    # (2k-4k) silently truncates thesis-length inputs.
    ollama_num_ctx: int = Field(
        default=32768,
        validation_alias="OLLAMA_NUM_CTX",
    )
    google_rate_limit_rps: float = Field(
        default=30.0,
        validation_alias="GOOGLE_RATE_LIMIT_RPS",
    )
    openai_rate_limit_rps: float = Field(
        default=10.0,
        validation_alias="OPENAI_RATE_LIMIT_RPS",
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
