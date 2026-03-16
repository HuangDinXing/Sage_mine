from .cover import CoverProcessor
from .front_matter import FrontMatterProcessor
from .language import LanguageProcessor
from .reference_section import ReferenceSectionProcessor
from .title import ConferenceTitleProcessor

__all__ = [
    "ConferenceTitleProcessor",
    "CoverProcessor",
    "FrontMatterProcessor",
    "LanguageProcessor",
    "ReferenceSectionProcessor",
]
