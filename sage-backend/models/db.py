"""Backward-compatible shim. Import from models directly instead."""

from models.affiliation import Affiliation
from models.author import Author
from models.base import Base
from models.conversation import Conversation
from models.image import Image
from models.keyword import Keyword
from models.reference import Reference
from models.review_task import ReviewTask
from models.thesis import Thesis
from models.thesis_metadata import ThesisMetadata
from models.thesis_settings import ThesisSettings
from models.user import User
from models.user_config import DEFAULT_LANGUAGE, LANGUAGE_CHOICES, UserConfig

__all__ = [
    "DEFAULT_LANGUAGE",
    "LANGUAGE_CHOICES",
    "Affiliation",
    "Author",
    "Base",
    "Conversation",
    "Image",
    "Keyword",
    "Reference",
    "ReviewTask",
    "Thesis",
    "ThesisMetadata",
    "ThesisSettings",
    "User",
    "UserConfig",
]
