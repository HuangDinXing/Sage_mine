"""
Dependency Injection Container for Ask My Thesis Application.

This module defines the main container that manages all application dependencies
using the dependency-injector framework.
"""

from dependency_injector import containers, providers

from agents.agent import Chatbot
from agents.common.notification import Notification
from agents.common.task_manager import TaskManager
from agents.extractor.thesis_extractor import ThesisExtractor
from agents.optimization.modification_analyzer import ModificationAnalyzer
from agents.optimization.optimize_thesis import OptimizeThesis
from agents.optimization.optimizer import Optimizer
from services.auth_service import AuthService
from services.conversation_service import ConversationService
from services.file_service import FileService
from services.formatter.latex_formatter import LaTeXFormatter
from services.formatter.markdown_formatter import MarkdownFormatter
from services.image_service import ImageService
from services.image_uri_parser import ImageUriParser
from services.pdf_converter import PdfConverter
from services.thesis_pdf_service import ThesisPdfService
from services.thesis_service import ThesisService
from services.upload_thesis_service import UploadThesisService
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
    thesis_vector = providers.Singleton(ThesisVector)
    auth_service = providers.Singleton(AuthService)
    conversation_service = providers.Singleton(ConversationService)
    thesis_service = providers.Singleton(ThesisService, thesis_vector=thesis_vector)
    image_service = providers.Singleton(ImageService)
    file_service = providers.Singleton(FileService)

    # Formatters
    markdown_formatter = providers.Singleton(MarkdownFormatter)
    latex_formatter = providers.Singleton(LaTeXFormatter)

    # Converters
    pdf_converter = providers.Singleton(PdfConverter)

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
    notification = providers.Singleton(
        Notification,
        connection_manager=connection_manager,
        jsonrpc_handler=jsonrpc_handler,
    )
    task_manager = providers.Singleton(TaskManager)
    chatbot_agent = providers.Singleton(
        Chatbot,
        notification=notification,
    )
    thesis_extractor = providers.Singleton(ThesisExtractor)

    # Optimization Agent
    modification_analyzer = providers.Factory(ModificationAnalyzer)
    optimizer = providers.Factory(Optimizer)
    optimize_thesis = providers.Factory(
        OptimizeThesis,
        optimizer=optimizer,
        modification_analyzer=modification_analyzer,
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
