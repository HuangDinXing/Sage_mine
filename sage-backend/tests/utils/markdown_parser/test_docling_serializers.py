"""Characterization tests for the docling custom component serializers.

These lock the behaviour our docling backend moved from post-processing into
serialization time, so a future docling-core upgrade that changes serializer
internals can't silently break it:
- ``CaptionedPictureSerializer``: image first (alt = precomputed caption via
  ``alt_by_ref``), caption block below; docling's default ``Image`` alt when no
  entry is supplied.
- ``TocAwareTableSerializer``: a ``DOCUMENT_INDEX`` table becomes the text-layer
  TOC placeholder token when a reconstruction context is active, and otherwise
  falls through to a normal pipe table.

Docs build a minimal ``DoclingDocument`` programmatically (no PDF, no models).
"""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

from docling_core.transforms.serializer.markdown import (
    MarkdownDocSerializer,
    MarkdownParams,
)
from docling_core.types.doc import (
    DocItemLabel,
    DoclingDocument,
    ImageRef,
    ImageRefMode,
    Size,
)
from docling_core.types.doc.document import (
    DOCUMENT_TOKENS_EXPORT_LABELS,
    BoundingBox,
    ProvenanceItem,
    TableData,
)

from utils.markdown_parser.backends.docling_serializers import (
    CaptionedPictureSerializer,
    TocAwareTableSerializer,
)
from utils.markdown_parser.toc import context as toc_context

if TYPE_CHECKING:
    import pytest


def _serialize(doc: DoclingDocument, alt_by_ref: dict[str, str]) -> str:
    """Run the same serializer stack the docling backend uses in _serialize_markdown."""
    return MarkdownDocSerializer(
        doc=doc,
        picture_serializer=CaptionedPictureSerializer(alt_by_ref),
        table_serializer=TocAwareTableSerializer(),
        params=MarkdownParams(
            labels=DOCUMENT_TOKENS_EXPORT_LABELS,
            image_mode=ImageRefMode.REFERENCED,
            escape_html=False,
        ),
    ).serialize().text


def _image_ref() -> ImageRef:
    return ImageRef(
        mimetype="image/png",
        dpi=72,
        size=Size(width=10, height=10),
        uri=Path("files/x.png"),
    )


def _index_table(doc: DoclingDocument, label: DocItemLabel, page_no: int = 2) -> None:
    doc.add_table(
        data=TableData(num_rows=1, num_cols=1, table_cells=[]),
        label=label,
        prov=ProvenanceItem(
            page_no=page_no,
            bbox=BoundingBox(l=0, t=0, r=1, b=1),
            charspan=(0, 0),
        ),
    )


class TestCaptionedPictureSerializer:
    def test_image_first_with_alt_then_caption_below(self) -> None:
        doc = DoclingDocument(name="t")
        caption = doc.add_text(label=DocItemLabel.CAPTION, text="Figure 1: sample")
        picture = doc.add_picture(image=_image_ref(), caption=caption)
        assert _serialize(doc, {picture.self_ref: "圖1"}) == (
            "![圖1](files/x.png)\n\nFigure 1: sample"
        )

    def test_alt_falls_back_to_docling_default_when_missing(self) -> None:
        # No alt_by_ref entry -> keep docling's own image text ("![Image](...)").
        doc = DoclingDocument(name="t")
        caption = doc.add_text(label=DocItemLabel.CAPTION, text="Figure 1: sample")
        doc.add_picture(image=_image_ref(), caption=caption)
        assert _serialize(doc, {}) == "![Image](files/x.png)\n\nFigure 1: sample"

    def test_picture_without_caption_emits_image_only(self) -> None:
        doc = DoclingDocument(name="t")
        picture = doc.add_picture(image=_image_ref())
        assert _serialize(doc, {picture.self_ref: "圖1"}) == "![圖1](files/x.png)"


class TestTocAwareTableSerializer:
    def test_document_index_swapped_for_placeholder_token(
        self,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        # A reconstruction context is active and the text-layer rebuild succeeds ->
        # the DOCUMENT_INDEX table becomes an inert placeholder token.
        monkeypatch.setattr(
            toc_context,
            "reconstruct_toc_markdown",
            lambda *_args, **_kwargs: "## 目錄\n\n- x\n",
        )
        doc = DoclingDocument(name="t")
        _index_table(doc, DocItemLabel.DOCUMENT_INDEX)
        with toc_context.toc_reconstruction(
            "dummy.pdf",
            mode="docling",
            file_name="f",
        ) as blocks:
            result = _serialize(doc, {})
        assert result == "TOCPLACEHOLDER0"
        assert blocks == {"TOCPLACEHOLDER0": "## 目錄\n\n- x\n"}

    def test_document_index_without_context_falls_through_to_table(self) -> None:
        # No active context -> stash returns None -> normal pipe-table serialization.
        doc = DoclingDocument(name="t")
        _index_table(doc, DocItemLabel.DOCUMENT_INDEX)
        result = _serialize(doc, {})
        assert "TOCPLACEHOLDER" not in result
        assert result.startswith("|")

    def test_normal_table_is_serialized_as_pipe_table(self) -> None:
        doc = DoclingDocument(name="t")
        _index_table(doc, DocItemLabel.TABLE)
        result = _serialize(doc, {})
        assert "TOCPLACEHOLDER" not in result
        assert result.startswith("|")
