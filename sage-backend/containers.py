from __future__ import annotations

from typing import TYPE_CHECKING

from dependency_injector import containers, providers

if TYPE_CHECKING:
    from agents.agent import Agent
    from agents.common.checkpoint_manager import CheckpointManager
    from agents.common.notification import Notification
    from agents.common.task_manager import TaskManager
    from agents.extractor.data_extractor import DataExtractor
    from agents.extractor.thesis_extractor import ThesisExtractor
    from agents.mistakes_analysis import MistakesAnalyzer, RuleAgent
    from benchmark.evaluator import BenchmarkEvaluator
    from benchmark.reporter import BenchmarkReporter
    from benchmark.runner import BenchmarkRunner
    from db.database import Database
    from services.api_key_service import APIKeyService
    from services.api_key_validator import APIKeyValidator
    from services.auth_service import AuthService
    from services.conversation_service import ConversationService
    from services.image_service import ImageService
    from services.thesis_analysis_service import ThesisAnalysisService
    from services.thesis_pdf_service import ThesisPdfService
    from services.thesis_service import ThesisService
    from services.upload_thesis_service import UploadThesisService
    from services.user_config_service import UserConfigService
    from utils.config import Config
    from utils.converter.bibtex_generator import BibTeXGenerator
    from utils.converter.docx_converter import DocxConverter
    from utils.converter.pdf_converter import PdfConverter
    from utils.converter.thesis_formatter import ThesisFormatter
    from utils.file_to_markdown import FileToMarkdown
    from websocket.connection_manager import ConnectionManager
    from websocket.method_registry import MethodRegistry


class ApplicationContainer(containers.DeclarativeContainer):
    _instance: ApplicationContainer | None = None
    _initialized = False

    def __new__(cls) -> ApplicationContainer:
        """Ensure global singleton instance."""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self) -> None:
        """Prevent duplicate initialization."""
        if self._initialized:
            return
        super().__init__()
        self.__class__._initialized = True  # noqa: SLF001

    # ==========================================================================
    # Core Services
    # ==========================================================================
    config: providers.Singleton[Config] = providers.Singleton("utils.config.Config")

    # Database - conditionally select based on environment
    database: providers.Selector[Database] = providers.Selector(
        config.provided.environment,
        testing=providers.Singleton("db.sqlite.SqliteDatabase"),
        dev=providers.Singleton("db.postgres.PostgresDataBase", config=config),
        prod=providers.Singleton("db.postgres.PostgresDataBase", config=config),
    )

    # ==========================================================================
    # Auth Service
    # ==========================================================================
    auth_service: providers.Singleton[AuthService] = providers.Singleton(
        "services.auth_service.AuthService",
        config=config,
    )
    # API Key Validator
    api_key_validator: providers.Singleton[APIKeyValidator] = providers.Singleton(
        "services.api_key_validator.APIKeyValidator",
    )

    # ==========================================================================
    # API Key Service
    # ==========================================================================
    api_key_service: providers.Singleton[APIKeyService] = providers.Singleton(
        "services.api_key_service.APIKeyService",
        config=config,
        api_key_validator=api_key_validator,
    )

    # ==========================================================================
    # User Config Service
    # ==========================================================================
    user_config_service: providers.Singleton[UserConfigService] = providers.Singleton(
        "services.user_config_service.UserConfigService",
        api_key_validator=api_key_validator,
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
    )
    image_service: providers.Singleton[ImageService] = providers.Singleton(
        "services.image_service.ImageService",
        config=config,
    )

    # ==========================================================================
    # Converters
    # ==========================================================================
    thesis_formatter: providers.Factory[ThesisFormatter] = providers.Factory(
        "utils.converter.thesis_formatter.ThesisFormatter",
    )
    bibtex_generator: providers.Factory[BibTeXGenerator] = providers.Factory(
        "utils.converter.bibtex_generator.BibTeXGenerator",
    )
    pdf_converter: providers.Factory[PdfConverter] = providers.Factory(
        "utils.converter.pdf_converter.PdfConverter",
        thesis_formatter=thesis_formatter,
        bibtex_generator=bibtex_generator,
    )
    docx_converter: providers.Factory[DocxConverter] = providers.Factory(
        "utils.converter.docx_converter.DocxConverter",
        thesis_formatter=thesis_formatter,
        bibtex_generator=bibtex_generator,
    )
    file_to_markdown: providers.Singleton[FileToMarkdown] = providers.Singleton(
        "utils.file_to_markdown.FileToMarkdown",
        config=config,
    )

    # ==========================================================================
    # Composite Services
    # ==========================================================================
    thesis_pdf_service: providers.Singleton[ThesisPdfService] = providers.Singleton(
        "services.thesis_pdf_service.ThesisPdfService",
        thesis_service=thesis_service,
        pdf_converter=pdf_converter,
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
        api_key_service=api_key_service,
        api_key_validator=api_key_validator,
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
    data_extractor: providers.Singleton[DataExtractor] = providers.Singleton(
        "agents.extractor.data_extractor.DataExtractor",
        model_name=large_model_name,
    )
    thesis_extractor: providers.Singleton[ThesisExtractor] = providers.Singleton(
        "agents.extractor.thesis_extractor.ThesisExtractor",
        data_extractor=data_extractor,
    )

    # ==========================================================================
    # Mistakes Analysis Agents
    # ==========================================================================
    rule_agent: providers.Factory[RuleAgent] = providers.Factory(
        "agents.mistakes_analysis.RuleAgent",
        model_name=large_model_name,
        sub_agent_model_name=medium_model_name,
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
            file_to_markdown=file_to_markdown,
            config=config,
            database=database,
            api_key_service=api_key_service,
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
            api_key_service=api_key_service,
            config=config,
            notification=notification,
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
    )
    benchmark_runner: providers.Factory[BenchmarkRunner] = providers.Factory(
        "benchmark.runner.BenchmarkRunner",
        evaluator=benchmark_evaluator,
        database=database,
        config=config,
    )

    # ==========================================================================
    # Lifecycle Methods
    # ==========================================================================
    async def shutdown(self) -> None:
        """Gracefully shutdown all resources managed by the container.

        This method is called during application shutdown to cleanup:
        - Database connections and engine
        - Checkpoint manager resources
        - Any other resources that need explicit cleanup

        Usage:
            In FastAPI lifespan or shutdown event:
            await container.shutdown()
        """
        errors = []

        # Cleanup CheckpointManager
        try:
            checkpoint_mgr = self.checkpoint_manager()
            if checkpoint_mgr:
                await checkpoint_mgr.release()
        except Exception as e:
            errors.append(f"CheckpointManager cleanup error: {e}")

        # Cleanup Database connections
        try:
            db: Database = self.database()
            if db and hasattr(db, "dispose"):
                await db.dispose()
        except Exception as e:
            errors.append(f"Database cleanup error: {e}")

        if errors:
            error_msg = "; ".join(errors)
            msg = f"Errors during container shutdown: {error_msg}"
            raise RuntimeError(msg)
