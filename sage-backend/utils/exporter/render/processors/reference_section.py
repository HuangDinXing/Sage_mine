from pathlib import Path
from typing import Any

from schemas.thesis import Reference
from utils.exporter.render.base import (
    MetadataDict,
    RenderContext,
    RenderProcessor,
    RenderState,
)

_CSL_DIR = Path(__file__).parent / "csl_styles"
_CSL_FILES = {
    "ieee": str(_CSL_DIR / "ieee.csl"),
    "nature": str(_CSL_DIR / "nature.csl"),
    "apa-numeric": str(_CSL_DIR / "apa-numeric.csl"),
}


_ENTRY_TYPE_MAP: dict[str, str] = {
    "article": "article-journal",
    "book": "book",
    "inproceedings": "paper-conference",
    "conference": "paper-conference",
    "misc": "article",
    "techreport": "report",
    "phdthesis": "thesis",
    "mastersthesis": "thesis",
    "incollection": "chapter",
    "proceedings": "book",
    "unpublished": "manuscript",
}


class ReferenceSectionProcessor(RenderProcessor):
    """Append references section and embed CSL references in metadata."""

    def process(self, state: RenderState, context: RenderContext) -> RenderState:
        if not context.thesis.references:
            return state

        lang = context.thesis.thesis_settings.language
        ref_title = "References" if lang == "en" else "參考文獻"

        reference_metdata: MetadataDict = {
            "references": [self._to_csl(ref) for ref in context.thesis.references],
            "csl": _CSL_FILES.get(
                context.thesis.thesis_settings.csl_style,
                _CSL_FILES["ieee"],
            ),
            "nocite": "@*",
            "reference-section-title": ref_title,
        }

        return RenderState(
            content=state.content,
            metadata=state.metadata | reference_metdata,
            header_includes=state.header_includes,
        )

    def _to_csl(self, ref: Reference) -> dict[str, Any]:  # noqa: C901
        entry: dict[str, Any] = {
            "id": ref.cite_key,
            "type": _ENTRY_TYPE_MAP.get(ref.entry_type.lower(), "article"),
        }

        if ref.title:
            entry["title"] = ref.title
        if ref.author:
            entry["author"] = self._parse_authors(ref.author)
        if ref.year:
            entry["issued"] = {"date-parts": [[ref.year]]}
        if ref.journal:
            entry["container-title"] = ref.journal
        elif ref.booktitle:
            entry["container-title"] = ref.booktitle
        if ref.volume:
            entry["volume"] = ref.volume
        if ref.number:
            entry["issue"] = ref.number
        if ref.pages:
            entry["page"] = ref.pages
        if ref.publisher:
            entry["publisher"] = ref.publisher
        if ref.url:
            entry["URL"] = ref.url
        if ref.note:
            entry["note"] = ref.note

        return entry

    def _parse_authors(self, author_str: str) -> list[dict[str, str]]:
        parts = [
            a.strip() for a in author_str.replace(" and ", ",").split(",") if a.strip()
        ]
        return [{"literal": name} for name in parts]
