from __future__ import annotations

from typing import TYPE_CHECKING

import httpx
from dependency_injector import containers, providers

if TYPE_CHECKING:
    from langchain_classic.storage import InMemoryStore

    from agents.agent import Agent
    from agents.common.checkpoint_manager import CheckpointManager
    from agents.common.notification import Notification
    from agents.common.task_manager import TaskManager
    from agents.parser.thesis_parser import ThesisParser
    from agents.review.pure_llm_reviewer import PureLLMReviewer
    from agents.review.reviewer import Reviewer
    from agents.review.rule_agent import RuleAgent
    from services.review_service import ReviewService
    from services.upload_service import UploadService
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
    # Core Services (Singletons)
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
    # Checkpoint Manager
    # ==========================================================================
    checkpoint_manager: providers.Singleton[CheckpointManager] = providers.Singleton(
        "agents.common.checkpoint_manager.CheckpointManager",
        config=config,
    )

    # ==========================================================================
    # Markdown Parsers & PDF Converter
    # ==========================================================================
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
    thesis_store: providers.Singleton[InMemoryStore] = providers.Singleton(
        "langgraph.store.memory.InMemoryStore",
    )
    agent: providers.Singleton[Agent] = providers.Singleton(
        "agents.agent.Agent",
        model_name=medium_model_name,
        checkpoint_manager=checkpoint_manager,
        notification=notification,
        config=config,
        database=database,
        store=thesis_store,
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
        store=thesis_store,
    )
    reviewer: providers.Factory[Reviewer] = providers.Factory(
        "agents.review.reviewer.Reviewer",
        rule_agent=rule_agent,
        store=thesis_store,
    )
    pure_llm_reviewer: providers.Factory[PureLLMReviewer] = providers.Factory(
        "agents.review.pure_llm_reviewer.PureLLMReviewer",
        config=config,
    )

    # ==========================================================================
    # Background Services (manage their own sessions)
    # ==========================================================================
    upload_service: providers.Singleton[UploadService] = providers.Singleton(
        "services.upload_service.UploadService",
        thesis_parser=thesis_parser,
        markdown_parser_factory=markdown_parser_factory,
        pdf_converter=pdf_converter,
        database=database,
        config=config,
    )

    review_service: providers.Singleton[ReviewService] = providers.Singleton(
        "services.review_service.ReviewService",
        database=database,
        reviewer=reviewer,
        pure_llm_reviewer=pure_llm_reviewer,
        config=config,
    )
