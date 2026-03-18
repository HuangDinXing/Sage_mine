from __future__ import annotations

from typing import TYPE_CHECKING

import httpx
from dependency_injector import containers, providers

if TYPE_CHECKING:
    from agents.agent import Agent
    from agents.common.checkpoint_manager import CheckpointManager
    from agents.common.notification import Notification
    from agents.common.task_manager import TaskManager
    from agents.parser.thesis_parser import ThesisParser
    from agents.review.reviewer import Reviewer
    from agents.review.rule_agent import RuleAgent
    from services.affiliation_service import AffiliationService
    from services.auth_service import AuthService
    from services.conversation_service import ConversationService
    from services.export_service import ExportService
    from services.image_service import ImageService
    from services.review_service import ReviewService
    from services.thesis_service import ThesisService
    from services.upload_service import UploadService
    from services.user_config_service import UserConfigService
    from utils.config import Config
    from utils.converter import PdfConverter
    from utils.jwt_util import JWTUtil
    from utils.markdown_parser import (
        DoclingMarkdownParser,
        MarkdownParserFactory,
        MarkerMarkdownParser,
    )
    from websocket import ConnectionManager, MethodRegistry


class ApplicationContainer(containers.DeclarativeContainer):
    # ==========================================================================
    # Core Services
    # ==========================================================================
    config: providers.Singleton[Config] = providers.Singleton("utils.config.Config")

    # Database - conditionally select based on environment
    database: providers.Selector = providers.Selector(
        config.provided.environment,
        testing=providers.Singleton("db.sqlite.SqliteDatabase"),
        dev=providers.Singleton("db.postgres.PostgresDataBase", config=config),
        prod=providers.Singleton("db.postgres.PostgresDataBase", config=config),
    )

    http_client: providers.Singleton[httpx.AsyncClient] = providers.Singleton(
        httpx.AsyncClient,
        timeout=httpx.Timeout(30.0),
    )

    # ==========================================================================
    # JWT Util
    # ==========================================================================
    jwt_util: providers.Singleton[JWTUtil] = providers.Singleton(
        "utils.jwt_util.JWTUtil",
        config=config,
    )

    # ==========================================================================
    # Auth Service
    # ==========================================================================
    auth_service: providers.Singleton[AuthService] = providers.Singleton(
        "services.auth_service.AuthService",
        jwt_util=jwt_util,
    )

    # ==========================================================================
    # User Config Service
    # ==========================================================================
    user_config_service: providers.Singleton[UserConfigService] = providers.Singleton(
        "services.user_config_service.UserConfigService",
    )

    # ==========================================================================
    # Affiliation Service
    # ==========================================================================
    affiliation_service: providers.Singleton[AffiliationService] = providers.Singleton(
        "services.affiliation_service.AffiliationService",
    )

    # ==========================================================================
    # Checkpoint Manager
    # ==========================================================================
    checkpoint_manager: providers.Singleton[CheckpointManager] = providers.Singleton(
        "agents.common.checkpoint_manager.CheckpointManager",
        config=config,
    )

    # ==========================================================================
    # Thesis & Image Services
    # ==========================================================================
    thesis_service: providers.Singleton[ThesisService] = providers.Singleton(
        "services.thesis_service.ThesisService",
        config=config,
        user_config_service=user_config_service,
    )
    image_service: providers.Singleton[ImageService] = providers.Singleton(
        "services.image_service.ImageService",
    )

    # ==========================================================================
    # Exporters
    # ==========================================================================
    export_service: providers.Singleton[ExportService] = providers.Singleton(
        "services.export_service.ExportService",
        thesis_service=thesis_service,
        affiliation_service=affiliation_service,
    )
    docling_markdown_parser: providers.Singleton[DoclingMarkdownParser] = (
        providers.Singleton(
            "utils.markdown_parser.docling_markdown_parser.DoclingMarkdownParser",
        )
    )
    marker_markdown_parser: providers.Singleton[MarkerMarkdownParser] = (
        providers.Singleton(
            "utils.markdown_parser.marker_markdown_parser.MarkerMarkdownParser",
        )
    )
    markdown_parser_factory: providers.Singleton[MarkdownParserFactory] = (
        providers.Singleton(
            "utils.markdown_parser.factory.MarkdownParserFactory",
            docling_parser=docling_markdown_parser,
            marker_parser=marker_markdown_parser,
        )
    )
    pdf_converter: providers.Singleton[PdfConverter] = providers.Singleton(
        "utils.converter.pdf_converter.PdfConverter",
    )

    # ==========================================================================
    # WebSocket Services
    # ==========================================================================
    method_registry: providers.Singleton[MethodRegistry] = providers.Singleton(
        "websocket.method_registry.MethodRegistry",
    )
    connection_manager: providers.Singleton[ConnectionManager] = providers.Singleton(
        "websocket.connection_manager.ConnectionManager",
        method_registry=method_registry,
    )

    # Model name providers for runtime per-user model creation
    large_model_name: providers.Callable[str] = providers.Callable(
        lambda cfg: cfg.large_llm_model,
        config,
    )
    medium_model_name: providers.Callable[str] = providers.Callable(
        lambda cfg: cfg.medium_llm_model,
        config,
    )
    small_model_name: providers.Callable[str] = providers.Callable(
        lambda cfg: cfg.small_llm_model,
        config,
    )
    summarization_model_name: providers.Callable[str] = providers.Callable(
        lambda cfg: cfg.small_llm_model,
        config,
    )

    # ==========================================================================
    # Notification & Task Manager
    # ==========================================================================
    notification: providers.Singleton[Notification] = providers.Singleton(
        "agents.common.notification.Notification",
        connection_manager=connection_manager,
    )
    task_manager: providers.Singleton[TaskManager] = providers.Singleton(
        "agents.common.task_manager.TaskManager",
    )

    # ==========================================================================
    # Agents
    # ==========================================================================
    agent: providers.Singleton[Agent] = providers.Singleton(
        "agents.agent.Agent",
        model_name=medium_model_name,
        checkpoint_manager=checkpoint_manager,
        notification=notification,
        config=config,
        database=database,
        user_config_service=user_config_service,
    )

    # ==========================================================================
    # Conversation Service
    # ==========================================================================
    conversation_service: providers.Singleton[ConversationService] = (
        providers.Singleton(
            "services.conversation_service.ConversationService",
            checkpoint_manager=checkpoint_manager,
            agent=agent,
        )
    )

    # ==========================================================================
    # Thesis Parser
    # ==========================================================================
    thesis_parser: providers.Singleton[ThesisParser] = providers.Singleton(
        "agents.parser.thesis_parser.ThesisParser",
    )

    # ==========================================================================
    # Review Agents
    # ==========================================================================
    rule_agent: providers.Factory[RuleAgent] = providers.Factory(
        "agents.review.rule_agent.RuleAgent",
        config=config,
    )
    reviewer: providers.Factory[Reviewer] = providers.Factory(
        "agents.review.reviewer.Reviewer",
        rule_agent=rule_agent,
    )

    # ==========================================================================
    # Upload Service
    # ==========================================================================
    upload_service: providers.Singleton[UploadService] = (
        providers.Singleton(
            "services.upload_service.UploadService",
            thesis_service=thesis_service,
            thesis_parser=thesis_parser,
            markdown_parser_factory=markdown_parser_factory,
            pdf_converter=pdf_converter,
            database=database,
            user_config_service=user_config_service,
        )
    )

    # ==========================================================================
    # Review Service
    # ==========================================================================
    review_service: providers.Singleton[ReviewService] = (
        providers.Singleton(
            "services.review_service.ReviewService",
            database=database,
            reviewer=reviewer,
            config=config,
            user_config_service=user_config_service,
        )
    )
