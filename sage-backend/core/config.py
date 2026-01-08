"""Application-level configuration extending environment config."""

from __future__ import annotations

from pydantic import Field
from pydantic_settings import BaseSettings


class AppConfig(BaseSettings):
    """
    Application-level configuration for FastAPI setup.

    Extends the environment-based Config with app-specific settings
    for middleware, CORS, static files, etc.
    """

    # Application Metadata
    app_title: str = Field(
        default="Sage API Service",
        description="Application title for OpenAPI docs",
    )
    app_description: str = Field(
        default="A REST API service for Sage",
        description="Application description for OpenAPI docs",
    )
    app_version: str = Field(
        default="1.0.0",
        description="Application version",
    )

    # API Configuration
    api_prefix: str = Field(
        default="/api",
        description="API route prefix",
    )
    redirect_slashes: bool = Field(
        default=False,
        description="Whether to redirect trailing slashes",
    )

    # CORS Configuration
    cors_origins: list[str] = Field(
        default=["*"],
        description="Allowed CORS origins",
    )
    cors_credentials: bool = Field(
        default=True,
        description="Allow credentials in CORS requests",
    )
    cors_methods: list[str] = Field(
        default=["*"],
        description="Allowed CORS methods",
    )
    cors_headers: list[str] = Field(
        default=["*"],
        description="Allowed CORS headers",
    )

    # Static Files Configuration
    static_files_directory: str = Field(
        default="/app/files",
        description="Directory for static file serving",
    )
    static_files_path: str = Field(
        default="/api/files",
        description="URL path for static files",
    )
    static_files_name: str = Field(
        default="files",
        description="Static files mount name",
    )

    # Rate Limiting Configuration
    rate_limit_default: str = Field(
        default="100/minute",
        description="Default rate limit",
    )

    # Logging Configuration
    logging_excluded_paths: frozenset[str] = Field(
        default=frozenset({"/health"}),
        description="Paths to exclude from request logging",
    )

    class Config:
        """Pydantic config."""

        env_prefix = "APP_"
        case_sensitive = False
