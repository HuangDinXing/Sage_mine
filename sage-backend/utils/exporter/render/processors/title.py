from __future__ import annotations

from utils.exporter.render.base import RenderContext, RenderProcessor, RenderState


class ThesisTitleProcessor(RenderProcessor):
    """Injects ntuthesis-compatible \\title{en}{zh} and \\author{en}{zh} into
    header_includes. ntuthesis redefines both commands to require two arguments,
    so pandoc's single-arg metadata approach would cause a compile error."""

    def process(self, state: RenderState, context: RenderContext) -> RenderState:
        title = context.thesis.title
        authors = " \\and ".join(a.name for a in context.thesis.authors)

        return RenderState(
            content=state.content,
            metadata=state.metadata,
            header_includes=[
                *state.header_includes,
                f"\\AtBeginDocument{{\\title{{{title}}}{{{title}}}}}",
                f"\\AtBeginDocument{{\\author{{{authors}}}{{{authors}}}}}",
            ],
        )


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
