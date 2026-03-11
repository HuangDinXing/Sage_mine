from __future__ import annotations

from typing import ClassVar

from utils.exporter.render.base import DocumentRenderer, RenderProcessor
from utils.exporter.render.processors.reference_section import ReferenceSectionProcessor
from utils.exporter.render.processors.title import ConferenceTitleProcessor


class ConferenceRenderer(DocumentRenderer):
    document_class: ClassVar[str] = "IEEEtran"
    class_options: ClassVar[list[str]] = ["conference"]

    def _get_processors(self) -> list[RenderProcessor]:
        return [
            ConferenceTitleProcessor(),
            ReferenceSectionProcessor(),
        ]
