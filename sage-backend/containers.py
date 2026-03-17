from __future__ import annotations

from typing import TYPE_CHECKING

import httpx
from dependency_injector import containers, providers

if TYPE_CHECKING:
    from agents.agent import Agent
    from agents.common.checkpoint_manager import CheckpointManager
    from agents.common.notification import Notification
    from agents.common.task_manager import TaskManager
    from agents.extractor.thesis_extractor import ThesisExtractor
    from agents.mistakes_analysis import MistakesAnalyzer, RuleAgent
    from benchmark.evaluator import BenchmarkEvaluator
    from benchmark.reporter import BenchmarkReporter
    from benchmark.runner import BenchmarkRunner
    from services.affiliation_service import AffiliationService
    from services.auth_service import AuthService
    from services.conversation_service import ConversationService
    from services.export_service import ExportService
    from services.image_service import ImageService
    from services.thesis_analysis_service import ThesisAnalysisService
    from services.thesis_service import ThesisService
    from services.upload_thesis_service import UploadThesisService
    from services.user_config_service import UserConfigService
    from utils.config import Config
    from utils.docling_file_to_markdown import DoclingFileToMarkdown
    from utils.marker_file_to_markdown import MarkerFileToMarkdown
    from websocket.connection_manager import ConnectionManager
    from websocket.method_registry import MethodRegistry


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
    # Auth Service
    # ==========================================================================
    auth_service: providers.Singleton[AuthService] = providers.Singleton(
        "services.auth_service.AuthService",
        config=config,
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
        config=config,
    )

    # ==========================================================================
    # Exporters
    # ==========================================================================
    export_service: providers.Singleton[ExportService] = providers.Singleton(
        "services.export_service.ExportService",
        thesis_service=thesis_service,
    )
    docling_file_to_markdown: providers.Singleton[DoclingFileToMarkdown] = (
        providers.Singleton(
            "utils.docling_file_to_markdown.DoclingFileToMarkdown",
            config=config,
        )
    )
    marker_file_to_markdown: providers.Singleton[MarkerFileToMarkdown] = (
        providers.Singleton(
            "utils.marker_file_to_markdown.MarkerFileToMarkdown",
            config=config,
        )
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
    # Data Extractors
    # ==========================================================================
    thesis_extractor: providers.Singleton[ThesisExtractor] = providers.Singleton(
        "agents.extractor.thesis_extractor.ThesisExtractor",
    )

    # ==========================================================================
    # Mistakes Analysis Agents
    # ==========================================================================
    rule_agent: providers.Factory[RuleAgent] = providers.Factory(
        "agents.mistakes_analysis.RuleAgent",
        config=config,
    )
    mistakes_analyzer: providers.Factory[MistakesAnalyzer] = providers.Factory(
        "agents.mistakes_analysis.MistakesAnalyzer",
        rule_agent=rule_agent,
    )

    # ==========================================================================
    # Upload Thesis Service
    # ==========================================================================
    upload_thesis_service: providers.Singleton[UploadThesisService] = (
        providers.Singleton(
            "services.upload_thesis_service.UploadThesisService",
            thesis_service=thesis_service,
            thesis_extractor=thesis_extractor,
            docling_converter=docling_file_to_markdown,
            marker_converter=marker_file_to_markdown,
            config=config,
            database=database,
            user_config_service=user_config_service,
        )
    )

    # ==========================================================================
    # Thesis Analysis Service
    # ==========================================================================
    thesis_analysis_service: providers.Singleton[ThesisAnalysisService] = (
        providers.Singleton(
            "services.thesis_analysis_service.ThesisAnalysisService",
            database=database,
            mistakes_analyzer=mistakes_analyzer,
            config=config,
            user_config_service=user_config_service,
        )
    )

    # ==========================================================================
    # Benchmark Services
    # ==========================================================================
    benchmark_reporter: providers.Factory[BenchmarkReporter] = providers.Factory(
        "benchmark.reporter.BenchmarkReporter",
    )
    benchmark_evaluator: providers.Factory[BenchmarkEvaluator] = providers.Factory(
        "benchmark.evaluator.BenchmarkEvaluator",
        mistakes_analyzer=mistakes_analyzer,
        thesis_service=thesis_service,
        upload_thesis_service=upload_thesis_service,
        config=config,
        database=database,
    )
    benchmark_runner: providers.Factory[BenchmarkRunner] = providers.Factory(
        "benchmark.runner.BenchmarkRunner",
        evaluator=benchmark_evaluator,
        database=database,
        config=config,
    )
