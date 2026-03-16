from __future__ import annotations

from utils.exporter.render.base import RenderContext, RenderProcessor, RenderState


class ConferenceTitleProcessor(RenderProcessor):
    """Sets title and author in metadata for standard single-arg \\title{} and
    \\author{} as used by IEEEtran."""

    def process(self, state: RenderState, context: RenderContext) -> RenderState:
        return RenderState(
            content=state.content,
            metadata=state.metadata
            | {
                "title": context.thesis.title,
                "author": [a.name for a in context.thesis.authors],
            },
            header_includes=state.header_includes,
        )
