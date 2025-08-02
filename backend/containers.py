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


class ApplicationContainer(containers.DeclarativeContainer):
    """
    主要的依賴注入容器，管理所有應用程式的服務依賴。

    使用 Singleton 作用域確保每個服務在應用程式生命週期中只有一個實例。
    """

    # Core Services - 核心服務
    auth_service = providers.Singleton(AuthService)
    conversation_service = providers.Singleton(ConversationService)
    thesis_service = providers.Singleton(ThesisService)
    optimize_service = providers.Singleton(OptimizeService)
    image_service = providers.Singleton(ImageService)
    file_service = providers.Singleton(FileService)

    # Formatters - 格式化服務
    markdown_formatter = providers.Singleton(MarkdownFormatter)
    latex_formatter = providers.Singleton(LaTeXFormatter)

    # Converters - 轉換服務
    pdf_converter = providers.Singleton(PdfConverter)

    # Agents and Extractors - 代理和提取器
    chatbot_agent = providers.Singleton(Chatbot)
    thesis_extractor = providers.Singleton(ThesisExtractor)

    # URI Parser - 使用 file_service 作為依賴
    image_uri_parser = providers.Singleton(
        ImageUriParser,
        file_service=file_service,
    )

    # Composite Services - 複合服務，依賴其他服務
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
