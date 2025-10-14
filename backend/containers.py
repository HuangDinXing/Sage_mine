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
from agents.image_reader.image_reader import ImageReader
from agents.mistakes_analysis import MistakesAnalyzer
from agents.mistakes_analysis.rule_agent import RuleAgent
from agents.mistakes_analysis.task_agent import TaskAgent
from agents.paragraph_checker.paragraph_checker import ParagraphChecker
from agents.reference_fetcher.reference_fetcher import ReferenceFetcher
from agents.retrieval import ThesisRetriever
from agents.self_rag.answer_grader import SelfRagAnswerGrader
from agents.self_rag.generator import SelfRagGenerator
from agents.self_rag.hallucination_grader import SelfRagHallucinationGrader
from agents.self_rag.question_rewriter import SelfRagQuestionRewriter
from agents.self_rag.retrieval_grader import SelfRagRetrievalGrader
from agents.self_rag.retriver import SelfRagRetriever
from agents.self_rag.self_rag import SelfRag
from services.auth_service import AuthService
from services.conversation_service import ConversationService
from services.file_service import FileService
from services.formatter.latex_formatter import LaTeXFormatter
from services.formatter.markdown_formatter import MarkdownFormatter
from services.image_service import ImageService
from services.image_uri_parser import ImageUriParser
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
    thesis_vector = providers.Singleton(ThesisVector)
    auth_service = providers.Singleton(AuthService, config=config)

    checkpoint_manager = providers.Singleton(CheckpointManager)

    thesis_service = providers.Singleton(
        ThesisService,
        thesis_vector=thesis_vector,
    )
    file_service = providers.Singleton(FileService)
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
        model=small_model,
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
    task_agent = providers.Factory(TaskAgent, model=small_model)
    rule_agent = providers.Factory(
        RuleAgent,
        plan_model=small_model,
        response_model=medium_model,
        task_agent=task_agent,
    )
    mistakes_analyzer = providers.Factory(
        MistakesAnalyzer,
        rule_agent=rule_agent,
    )

    # Thesis Retrieval Agent
    thesis_retriever = providers.Factory(ThesisRetriever, thesis_vector=thesis_vector)

    # Reference Fetcher Agent
    reference_fetcher = providers.Factory(ReferenceFetcher)

    # Image Reader Agent
    image_reader = providers.Factory(ImageReader, file_service=file_service)

    # Paragraph Checker Agent
    paragraph_checker = providers.Factory(ParagraphChecker)

    # Slef RAG Agent
    self_rag_retriever = providers.Factory(
        SelfRagRetriever,
        thesis_vector=thesis_vector,
    )
    self_rag_retrieval_grader = providers.Factory(
        SelfRagRetrievalGrader,
        model=small_model,
    )
    self_rag_question_rewriter = providers.Factory(
        SelfRagQuestionRewriter,
        model=medium_model,
    )
    self_rag_hallucination_grader = providers.Factory(
        SelfRagHallucinationGrader,
        model=small_model,
    )
    self_rag_generator = providers.Factory(SelfRagGenerator, model=large_model)
    self_rag_answer_grader = providers.Factory(SelfRagAnswerGrader, model=small_model)
    self_rag = providers.Factory(
        SelfRag,
        self_rag_retriever=self_rag_retriever,
        self_rag_retrieval_grader=self_rag_retrieval_grader,
        self_rag_question_rewriter=self_rag_question_rewriter,
        self_rag_hallucination_grader=self_rag_hallucination_grader,
        self_rag_generator=self_rag_generator,
        self_rag_answer_grader=self_rag_answer_grader,
    )

    # Diagram Agent
    mermaid_generation = providers.Factory(MermaidGeneration, model=medium_model)
    diagram_generation = providers.Factory(
        DiagramGeneration,
        thesis_retriever=self_rag_retriever,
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
    )
