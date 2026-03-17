"""Thesis Parser package initialization."""

from .exceptions import ThesisParsingError
from .thesis_parser import ThesisParser

__all__ = ["ThesisParser", "ThesisParsingError"]
