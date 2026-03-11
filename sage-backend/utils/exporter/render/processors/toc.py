from __future__ import annotations

from dataclasses import dataclass, field, replace

from utils.exporter.render.base import RenderContext, RenderProcessor, RenderState


@dataclass(frozen=True)
class TocProcessor(RenderProcessor):
    """Enables table of contents, list of figures, and list of tables via cls flags.

    The cls controls rendering order inside \\makethesisfrontmatter;
    this processor only enables the sections needed.
    """

    lof: bool = False
    lot: bool = False

    def process(self, state: RenderState, _context: RenderContext) -> RenderState:
        includes = [*state.header_includes, "\\enablethesistoc"]
        if self.lof:
            includes.append("\\enablelistoffigures")
        if self.lot:
            includes.append("\\enablelistoftables")

        return replace(
            state,
            metadata={**state.metadata, "numbersections": True},
            header_includes=includes,
        )
