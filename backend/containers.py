"""
Dependency Injection Container for Ask My Thesis Application.

This module defines the main container that manages all application dependencies
using the dependency-injector framework.
"""

from dependency_injector import containers, providers

from agents.agent import Chatbot
from agents.extractor.thesis_extractor import ThesisExtractor
from services.auth_service import AuthService
from services.conversation_service import ConversationService
from services.file_service import FileService
from services.formatter.latex_formatter import LaTeXFormatter
from services.formatter.markdown_formatter import MarkdownFormatter
from services.image_service import ImageService
from services.image_uri_parser import ImageUriParser
from services.optimize_service import OptimizeService
from services.pdf_converter import PdfConverter
from services.thesis_pdf_service import ThesisPdfService
from services.thesis_service import ThesisService
from services.upload_thesis_service import UploadThesisService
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
    auth_service = providers.Singleton(AuthService)
    conversation_service = providers.Singleton(ConversationService)
    thesis_service = providers.Singleton(ThesisService)
    optimize_service = providers.Singleton(OptimizeService)
    image_service = providers.Singleton(ImageService)
    file_service = providers.Singleton(FileService)

    # Formatters
    markdown_formatter = providers.Singleton(MarkdownFormatter)
    latex_formatter = providers.Singleton(LaTeXFormatter)

    # Converters
    pdf_converter = providers.Singleton(PdfConverter)

    # Agents and extractors
    chatbot_agent = providers.Singleton(Chatbot)
    thesis_extractor = providers.Singleton(ThesisExtractor)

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

    upload_thesis_service = providers.Singleton(
        UploadThesisService,
        thesis_service=thesis_service,
        image_uri_parser=image_uri_parser,
        markdown_formatter=markdown_formatter,
        latex_formatter=latex_formatter,
        thesis_extractor=thesis_extractor,
    )

    # WebSocket services
    jsonrpc_handler = providers.Singleton(JSONRPCHandler)
    method_registry = providers.Singleton(MethodRegistry)
    connection_manager = providers.Singleton(
        ConnectionManager,
        jsonrpc_handler=jsonrpc_handler,
        method_registry=method_registry,
    )
