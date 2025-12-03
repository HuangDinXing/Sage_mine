from typing import TYPE_CHECKING

from dependency_injector import containers, providers

if TYPE_CHECKING:
    from db.database import Database


class ApplicationContainer(containers.DeclarativeContainer):
    _instance = None
    _initialized = False

    def __new__(cls):
        """Ensure global singleton instance."""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        """Prevent duplicate initialization."""
        if self._initialized:
            return
        super().__init__()
        self.__class__._initialized = True

    # ==========================================================================
    # Core Services
    # ==========================================================================
    config = providers.Singleton("utils.config.Config")

    # Database - conditionally select based on environment
    database = providers.Selector(
        config.provided.environment,
        testing=providers.Singleton("db.sqlite.SqliteDatabase"),
        dev=providers.Singleton("db.postgres.PostgresDataBase", config=config),
        prod=providers.Singleton("db.postgres.PostgresDataBase", config=config),
    )

    # ==========================================================================
    # Vector Store & Extractors
    # ==========================================================================
    thesis_vector = providers.Singleton(
        "utils.thesis_vector.ThesisVector", config=config
    )

    # ==========================================================================
    # Auth Service
    # ==========================================================================
    auth_service = providers.Singleton(
        "services.auth_service.AuthService", config=config
    )

    # ==========================================================================
    # Checkpoint Manager
    # ==========================================================================
    checkpoint_manager = providers.Singleton(
        "agents.common.checkpoint_manager.CheckpointManager",
        config=config,
    )

    # ==========================================================================
    # File & Thesis Services
    # ==========================================================================
    file_service = providers.Singleton(
        "services.file_service.FileService", config=config
    )
    thesis_service = providers.Singleton(
        "services.thesis_service.ThesisService",
        file_service=file_service,
        thesis_vector=thesis_vector,
    )
    image_service = providers.Singleton(
        "services.image_service.ImageService",
        file_service=file_service,
    )

    # ==========================================================================
    # Formatters
    # ==========================================================================
    markdown_formatter = providers.Singleton(
        "services.formatter.markdown_formatter.MarkdownFormatter"
    )
    latex_formatter = providers.Singleton(
        "services.formatter.latex_formatter.LaTeXFormatter"
    )

    # ==========================================================================
    # Converters
    # ==========================================================================
    thesis_formatter = providers.Factory(
        "utils.converter.thesis_formatter.ThesisFormatter"
    )
    bibtex_generator = providers.Factory(
        "utils.converter.bibtex_generator.BibTeXGenerator"
    )
    pdf_converter = providers.Factory(
        "utils.converter.pdf_converter.PdfConverter",
        thesis_formatter=thesis_formatter,
        bibtex_generator=bibtex_generator,
    )
    docx_converter = providers.Factory(
        "utils.converter.docx_converter.DocxConverter",
        thesis_formatter=thesis_formatter,
        bibtex_generator=bibtex_generator,
    )

    # ==========================================================================
    # URI Parser
    # ==========================================================================
    image_uri_parser = providers.Singleton(
        "services.image_uri_parser.ImageUriParser",
        file_service=file_service,
    )

    # ==========================================================================
    # Composite Services
    # ==========================================================================
    thesis_pdf_service = providers.Singleton(
        "services.thesis_pdf_service.ThesisPdfService",
        thesis_service=thesis_service,
        pdf_converter=pdf_converter,
    )

    # ==========================================================================
    # WebSocket Services
    # ==========================================================================
    jsonrpc_handler = providers.Singleton("websocket.jsonrpc.JSONRPCHandler")
    method_registry = providers.Singleton("websocket.method_registry.MethodRegistry")
    connection_manager = providers.Singleton(
        "websocket.connection_manager.ConnectionManager",
        jsonrpc_handler=jsonrpc_handler,
        method_registry=method_registry,
    )

    # ==========================================================================
    # Models (LLM)
    # ==========================================================================
    small_model = providers.Singleton("agents.common.models.SmallModel", config=config)
    medium_model = providers.Singleton(
        "agents.common.models.MediumModel", config=config
    )
    large_model = providers.Singleton("agents.common.models.LargeModel", config=config)
    summarization_model = providers.Singleton(
        "agents.common.models.SummarizationModel", config=config
    )

    # ==========================================================================
    # Notification & Task Manager
    # ==========================================================================
    notification = providers.Singleton(
        "agents.common.notification.Notification",
        connection_manager=connection_manager,
        jsonrpc_handler=jsonrpc_handler,
    )
    task_manager = providers.Singleton("agents.common.task_manager.TaskManager")

    # ==========================================================================
    # Agents
    # ==========================================================================
    agent = providers.Singleton(
        "agents.agent.Agent",
        model=large_model,
        checkpoint_manager=checkpoint_manager,
        notification=notification,
    )

    # ==========================================================================
    # Conversation Service
    # ==========================================================================
    conversation_service = providers.Singleton(
        "services.conversation_service.ConversationService",
        checkpoint_manager=checkpoint_manager,
        agent=agent,
    )

    # ==========================================================================
    # Data Extractors
    # ==========================================================================
    data_extractor = providers.Singleton(
        "agents.extractor.data_extractor.DataExtractor",
        model=large_model,
    )
    thesis_extractor = providers.Singleton(
        "agents.extractor.thesis_extractor.ThesisExtractor",
        data_extractor=data_extractor,
    )

    # ==========================================================================
    # Operations Agent
    # ==========================================================================
    diff_to_operation = providers.Factory(
        "agents.diff_to_operation.diff_to_operation.DiffToOperation",
        model=medium_model,
    )

    # ==========================================================================
    # Mistakes Analysis Agents
    # ==========================================================================
    rule_agent = providers.Factory(
        "agents.mistakes_analysis.RuleAgent",
        model=large_model,
    )
    mistakes_analyzer = providers.Factory(
        "agents.mistakes_analysis.MistakesAnalyzer",
        rule_agent=rule_agent,
    )

    # ==========================================================================
    # Diagram Agents
    # ==========================================================================
    mermaid_generation = providers.Factory(
        "agents.diagram.mermaid_generation.MermaidGeneration",
        model=medium_model,
    )
    diagram_generation = providers.Factory(
        "agents.diagram.diagram_generation.DiagramGeneration",
        thesis_vector=thesis_vector,
        mermaid_generation=mermaid_generation,
        notification=notification,
    )

    # ==========================================================================
    # Upload Thesis Service
    # ==========================================================================
    upload_thesis_service = providers.Singleton(
        "services.upload_thesis_service.UploadThesisService",
        thesis_service=thesis_service,
        image_uri_parser=image_uri_parser,
        markdown_formatter=markdown_formatter,
        latex_formatter=latex_formatter,
        thesis_extractor=thesis_extractor,
        file_service=file_service,
        config=config,
    )

    # ==========================================================================
    # Benchmark Services
    # ==========================================================================
    benchmark_reporter = providers.Factory("benchmark.reporter.BenchmarkReporter")
    benchmark_evaluator = providers.Factory(
        "benchmark.evaluator.BenchmarkEvaluator",
        mistakes_analyzer=mistakes_analyzer,
        thesis_service=thesis_service,
        upload_thesis_service=upload_thesis_service,
    )
    benchmark_runner = providers.Factory(
        "benchmark.runner.BenchmarkRunner",
        evaluator=benchmark_evaluator,
        database=database,
        thesis_vector=thesis_vector,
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
