from __future__ import annotations

from utils.exporter.render.base import RenderContext, RenderProcessor, RenderState


class CoverProcessor(RenderProcessor):
    def process(self, state: RenderState, context: RenderContext) -> RenderState:
        thesis = context.thesis
        meta = thesis.thesis_metadata
        aff = context.affiliation

        title = thesis.title
        authors = " \\and ".join(a.name for a in thesis.authors)
        keywords = ", ".join(k.name for k in thesis.keywords)

        advisor = meta.advisor if meta else ""
        doi = meta.doi if meta else ""
        defense_year = meta.defense_year if meta else ""
        defense_month = meta.defense_month if meta else ""
        defense_day = meta.defense_day if meta else ""

        institution = aff.institution if aff else ""
        college = aff.college if aff else ""
        department = aff.department if aff else ""

        # Fields are set directly in the preamble so they are ready when cls's
        # \AtBeginDocument fires. \thesistitle and \thesisauthor are used instead
        # of \title / \author to avoid conflicting with Pandoc's template.
        includes = [
            *state.header_includes,
            f"\\university{{{institution}}}",
            f"\\college{{{college}}}",
            f"\\department{{{department}}}",
            f"\\thesistitle{{{title}}}",
            f"\\thesisauthor{{{authors}}}",
            f"\\advisor{{{advisor}}}",
            f"\\defenseyear{{{defense_year}}}",
            f"\\defensemonth{{{defense_month}}}",
            f"\\defenseday{{{defense_day}}}",
        ]
        if doi:
            includes.append(f"\\doi{{{doi}}}")
        if keywords:
            includes.append(f"\\keywords{{{keywords}}}")
        includes.append("\\enablethesiscover")

        return RenderState(
            content=state.content,
            metadata=state.metadata,
            header_includes=includes,
        )
