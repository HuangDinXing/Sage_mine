from __future__ import annotations

from utils.exporter.render.base import RenderContext, RenderProcessor, RenderState


class FrontMatterProcessor(RenderProcessor):
    """Injects abstract and acknowledgement content into the cls via setters.

    The cls defines the rendering order via \\makethesisfrontmatter;
    this processor only supplies the data.
    """

    def process(self, state: RenderState, context: RenderContext) -> RenderState:
        thesis = context.thesis
        includes = list(state.header_includes)

        if thesis.abstract:
            keywords_block = ""
            if thesis.keywords:
                kw_str = ", ".join(k.name for k in thesis.keywords)
                keywords_block = f"\n\n\\thesiskeywords{{{kw_str}}}"
            includes.append(f"\\setthesisabstract{{{thesis.abstract}{keywords_block}}}")

        if thesis.acknowledgement:
            includes.append(f"\\setthesisacknowledgement{{{thesis.acknowledgement}}}")

        return RenderState(
            content=state.content,
            metadata=state.metadata,
            header_includes=includes,
        )
