from typing import Literal

from utils.exporter.render.base import DocumentRenderer
from utils.exporter.render.conference import ConferenceRenderer
from utils.exporter.render.thesis import ThesisRenderer


class RendererFactory:
    @classmethod
    def get_renderer(
        cls,
        template_name: Literal["thesis", "conference"],
    ) -> DocumentRenderer:
        match template_name:
            case "thesis":
                return ThesisRenderer()
            case "conference":
                return ConferenceRenderer()
