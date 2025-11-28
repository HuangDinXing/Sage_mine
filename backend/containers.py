from dependency_injector import containers, providers

from agents.agent import Agent
from agents.common.checkpoint_manager import CheckpointManager
from agents.common.models import (
    LargeModel,
    MediumModel,
    SmallModel,
    SummarizationModel,
)
from agents.common.notification import Notification
from agents.common.task_manager import TaskManager
from agents.diagram.diagram_generation import DiagramGeneration
from agents.diagram.mermaid_generation import MermaidGeneration
from agents.diff_to_operation.diff_to_operation import DiffToOperation
from agents.extractor.data_extractor import DataExtractor
from agents.extractor.thesis_extractor import ThesisExtractor
from agents.image_reader.image_checker import ImageChecker
from agents.image_reader.image_quality_assessor import ImageQualityAssessor
from agents.image_reader.image_reader import ImageReader
from agents.mistakes_analysis import MistakesAnalyzer
from agents.mistakes_analysis.rule_agent import RuleAgent
from agents.mistakes_analysis.task_agent import TaskAgent
from agents.paragraph_checker.paragraph_checker import ParagraphChecker
from agents.retrieval.toc_extractor import TocExtractor
from agents.style_reader.image_cross_page_detector import ImageCrossPageDetector
from agents.style_reader.style_reader import StyleReader
from agents.style_reader.table_cross_page_detector import TableCrossPageDetector
from db import PostgresDataBase, SqliteDatabase
from db.database import Database
from services.auth_service import AuthService
from services.conversation_service import ConversationService
from services.file_service import FileService
from services.formatter.latex_formatter import LaTeXFormatter
from services.formatter.markdown_formatter import MarkdownFormatter
from services.image_service import ImageService
from services.image_uri_parser import ImageUriParser
from services.report_generator import ReportGenerator
from services.thesis_pdf_service import ThesisPdfService
from services.thesis_service import ThesisService
from services.upload_thesis_service import UploadThesisService
from utils.config import Config
from utils.converter.bibtex_generator import BibTeXGenerator
from utils.converter.docx_converter import DocxConverter
from utils.converter.pdf_converter import PdfConverter
from utils.converter.thesis_formatter import ThesisFormatter
from utils.thesis_vector import ThesisVector
from websocket.connection_manager import ConnectionManager
from websocket.jsonrpc import JSONRPCHandler
from websocket.method_registry import MethodRegistry


class ApplicationContainer(containers.DeclarativeContainer):
    """
    Main dependency injection container managing all application service dependencies.

    Uses Singleton scope to ensure each service has only one instance
    throughout the application lifecycle.
    """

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

    # Core services
    config = providers.Singleton(Config)

    # Database - conditionally select based on environment
    database = providers.Selector(
        config.provided.environment,
        testing=providers.Singleton(SqliteDatabase),
        dev=providers.Singleton(PostgresDataBase, config=config),
        prod=providers.Singleton(PostgresDataBase, config=config),
    )

    thesis_vector = providers.Singleton(ThesisVector, config=config)
    toc_extractor = providers.Singleton(TocExtractor)
    auth_service = providers.Singleton(AuthService, config=config)

    checkpoint_manager = providers.Singleton(
        CheckpointManager,
        config=config,
    )

    file_service = providers.Singleton(FileService, config=config)
    thesis_service = providers.Singleton(
        ThesisService,
        file_service=file_service,
        thesis_vector=thesis_vector,
    )
    image_service = providers.Singleton(ImageService, file_service=file_service)

    # Formatters
    markdown_formatter = providers.Singleton(MarkdownFormatter)
    latex_formatter = providers.Singleton(LaTeXFormatter)

    # Converters
    thesis_formatter = providers.Factory(ThesisFormatter)
    bibtex_generator = providers.Factory(BibTeXGenerator)
    pdf_converter = providers.Factory(
        PdfConverter,
        thesis_formatter=thesis_formatter,
        bibtex_generator=bibtex_generator,
    )
    docx_converter = providers.Factory(
        DocxConverter,
        thesis_formatter=thesis_formatter,
        bibtex_generator=bibtex_generator,
    )

    # URI parser
    image_uri_parser = providers.Singleton(
        ImageUriParser,
        file_service=file_service,
    )

    # Composite services
    thesis_pdf_service = providers.Singleton(
        ThesisPdfService,
        thesis_service=thesis_service,
        pdf_converter=pdf_converter,
    )

    # WebSocket services
    jsonrpc_handler = providers.Singleton(JSONRPCHandler)
    method_registry = providers.Singleton(MethodRegistry)
    connection_manager = providers.Singleton(
        ConnectionManager,
        jsonrpc_handler=jsonrpc_handler,
        method_registry=method_registry,
    )

    # Agents and extractors
    small_model = providers.Singleton(SmallModel, config=config)
    medium_model = providers.Singleton(MediumModel, config=config)
    large_model = providers.Singleton(LargeModel, config=config)
    summarization_model = providers.Singleton(SummarizationModel, config=config)
    notification = providers.Singleton(
        Notification,
        connection_manager=connection_manager,
        jsonrpc_handler=jsonrpc_handler,
    )
    task_manager = providers.Singleton(TaskManager)
    agent = providers.Singleton(
        Agent,
        notification=notification,
        model=medium_model,
        summarization_model=summarization_model,
        checkpoint_manager=checkpoint_manager,
        config=config,
    )

    conversation_service = providers.Singleton(
        ConversationService,
        checkpoint_manager=checkpoint_manager,
        agent=agent,
    )

    data_extractor = providers.Singleton(DataExtractor, model=large_model)
    thesis_extractor = providers.Singleton(
        ThesisExtractor,
        data_extractor=data_extractor,
    )

    # Operations agent
    diff_to_operation = providers.Factory(DiffToOperation, model=medium_model)

    # Mistakes Analysis Agent
    task_agent = providers.Factory(TaskAgent, model=large_model)
    rule_agent = providers.Factory(
        RuleAgent,
        plan_model=large_model,
        response_model=large_model,
        task_agent=task_agent,
    )
    mistakes_analyzer = providers.Factory(
        MistakesAnalyzer,
        rule_agent=rule_agent,
    )

    # Report Generator Service
    report_generator = providers.Factory(ReportGenerator)

    # Image Reader Agent
    image_reader = providers.Factory(ImageReader)

    # Image Quality Assessor
    image_quality_assessor = providers.Factory(
        ImageQualityAssessor,
    )

    # Image Checker Agent
    image_checker = providers.Factory(
        ImageChecker,
        model=large_model,
        image_reader=image_reader,
    )

    # Paragraph Checker Agent
    paragraph_checker = providers.Factory(ParagraphChecker)
    style_reader = providers.Factory(StyleReader)

    # Cross Page Detectors
    image_cross_page_detector = providers.Factory(ImageCrossPageDetector)
    table_cross_page_detector = providers.Factory(TableCrossPageDetector)

    # Diagram Agent
    mermaid_generation = providers.Factory(MermaidGeneration, model=medium_model)
    diagram_generation = providers.Factory(
        DiagramGeneration,
        thesis_vector=thesis_vector,
        mermaid_generation=mermaid_generation,
        notification=notification,
    )

    upload_thesis_service = providers.Singleton(
        UploadThesisService,
        thesis_service=thesis_service,
        image_uri_parser=image_uri_parser,
        markdown_formatter=markdown_formatter,
        latex_formatter=latex_formatter,
        thesis_extractor=thesis_extractor,
        file_service=file_service,
        config=config,
    )

    # Benchmark services
    from benchmark.evaluator import BenchmarkEvaluator
    from benchmark.reporter import BenchmarkReporter
    from benchmark.runner import BenchmarkRunner

    benchmark_reporter = providers.Factory(BenchmarkReporter)

    benchmark_evaluator = providers.Factory(
        BenchmarkEvaluator,
        mistakes_analyzer=mistakes_analyzer,
        thesis_service=thesis_service,
        upload_thesis_service=upload_thesis_service,
    )

    benchmark_runner = providers.Factory(
        BenchmarkRunner,
        evaluator=benchmark_evaluator,
        database=database,
        thesis_vector=thesis_vector,
    )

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
            checkpoint_manager = self.checkpoint_manager()
            if checkpoint_manager:
                await checkpoint_manager.release()
        except Exception as e:
            errors.append(f"CheckpointManager cleanup error: {e}")

        # Cleanup Database connections
        try:
            database: Database = self.database()
            if database and hasattr(database, "dispose"):
                await database.dispose()
        except Exception as e:
            errors.append(f"Database cleanup error: {e}")

        if errors:
            error_msg = "; ".join(errors)
            msg = f"Errors during container shutdown: {error_msg}"
            raise RuntimeError(msg)
