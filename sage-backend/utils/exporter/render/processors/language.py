from __future__ import annotations

from utils.exporter.render.base import RenderContext, RenderProcessor, RenderState


class LanguageProcessor(RenderProcessor):
    """Injects the language class option into classoption based on thesis settings."""

    def process(self, state: RenderState, context: RenderContext) -> RenderState:
        lang = context.thesis.thesis_settings.language
        lang_option = "english" if lang == "en" else "chinese"

        existing = list(state.metadata.get("classoption", []))
        return RenderState(
            content=state.content,
            metadata=state.metadata | {"classoption": [*existing, lang_option]},
            header_includes=state.header_includes,
        )
