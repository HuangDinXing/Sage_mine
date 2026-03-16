from __future__ import annotations

from typing import cast

from utils.exporter.render.base import (
    MetadataDict,
    RenderContext,
    RenderProcessor,
    RenderState,
)


class LanguageProcessor(RenderProcessor):
    """Injects the language class option into classoption based on thesis settings."""

    def process(self, state: RenderState, context: RenderContext) -> RenderState:
        lang = context.thesis.thesis_settings.language
        lang_option = "english" if lang == "en" else "chinese"

        existing = cast("list[str]", state.metadata.get("classoption", []))
        updated: MetadataDict = {
            **state.metadata,
            "classoption": [*existing, lang_option],
        }
        return RenderState(
            content=state.content,
            metadata=updated,
            header_includes=state.header_includes,
        )
