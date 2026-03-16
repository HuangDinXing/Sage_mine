from __future__ import annotations

from typing import ClassVar

from utils.exporter.render.base import DocumentRenderer, RenderProcessor
from utils.exporter.render.processors.cover import CoverProcessor
from utils.exporter.render.processors.front_matter import FrontMatterProcessor
from utils.exporter.render.processors.language import LanguageProcessor
from utils.exporter.render.processors.reference_section import ReferenceSectionProcessor
from utils.exporter.render.processors.toc import TocProcessor


class ThesisRenderer(DocumentRenderer):
    document_class: ClassVar[str] = "thesis"

    def _get_processors(self) -> list[RenderProcessor]:
        return [
            LanguageProcessor(),
            TocProcessor(lof=True, lot=True),
            CoverProcessor(),
            FrontMatterProcessor(),
            ReferenceSectionProcessor(),
        ]
