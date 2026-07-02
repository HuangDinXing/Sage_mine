"""Custom docling component serializers: emit the markdown we want at
serialization time instead of repairing docling's output afterwards.

docling's default puts a figure caption *above* the image with an empty/``Image``
alt, and serializes a DOCUMENT_INDEX (table of contents) as a table.

* ``CaptionedPictureSerializer`` emits the image first with the caption as its alt
  text, then the caption block below it. Alt text (caption, else ``圖N``, plus a
  ``(無法讀取)`` marker) is precomputed while saving images and passed in as
  ``alt_by_ref`` keyed by picture ``self_ref``.
* ``TocAwareTableSerializer`` swaps a DOCUMENT_INDEX table for a placeholder token
  that ``toc.context`` rebuilds from the text layer -- a passed-in serializer
  instead of a global ``MarkdownTableSerializer.serialize`` monkeypatch.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from docling_core.transforms.serializer.common import create_ser_result
from docling_core.transforms.serializer.markdown import (
    MarkdownParams,
    MarkdownPictureSerializer,
    MarkdownTableSerializer,
)
from docling_core.types.doc import DocItemLabel

from utils.markdown_parser.base import escape_image_alt
from utils.markdown_parser.toc.context import stash_toc_placeholder

if TYPE_CHECKING:
    from docling_core.transforms.serializer.base import (
        BaseDocSerializer,
        SerializationResult,
    )
    from docling_core.types.doc import DoclingDocument, PictureItem, TableItem


class CaptionedPictureSerializer(MarkdownPictureSerializer):
    """Image first (alt = caption), caption block below it."""

    def __init__(self, alt_by_ref: dict[str, str]) -> None:
        super().__init__()
        self._alt_by_ref = alt_by_ref

    def serialize(
        self,
        *,
        item: PictureItem,
        doc_serializer: BaseDocSerializer,
        doc: DoclingDocument,
        **kwargs: Any,
    ) -> SerializationResult:
        params = MarkdownParams(**kwargs)
        parts: list[str] = []

        if item.self_ref not in doc_serializer.get_excluded_refs(**kwargs):
            img_res = self._serialize_image_part(
                item=item,
                doc=doc,
                image_mode=params.image_mode,
                image_placeholder=params.image_placeholder,
            )
            if img_res.text:
                alt = self._alt_by_ref.get(item.self_ref)
                parts.append(
                    img_res.text.replace("![Image](", f"![{escape_image_alt(alt)}](", 1)
                    if alt
                    else img_res.text
                )

        cap_res = doc_serializer.serialize_captions(item=item, **kwargs)
        if cap_res.text:
            parts.append(cap_res.text)

        return create_ser_result(text="\n\n".join(parts), span_source=item)


class TocAwareTableSerializer(MarkdownTableSerializer):
    """Swap a DOCUMENT_INDEX table for the text-layer TOC placeholder token."""

    def serialize(
        self,
        *,
        item: TableItem,
        doc_serializer: BaseDocSerializer,
        doc: DoclingDocument,
        **kwargs: Any,
    ) -> SerializationResult:
        # Per-region swap for a text-layer rebuild (toc.context); a whole-doc
        # short-circuit would drop every non-TOC page.
        if item.label == DocItemLabel.DOCUMENT_INDEX:
            page_no = item.prov[0].page_no if item.prov else None
            page_index = page_no - 1 if page_no else 0
            # docling already emits the page's "目錄" title as its own heading.
            token = stash_toc_placeholder(page_index, include_title=False)
            if token is not None:
                return create_ser_result(text=token, span_source=item)
        return super().serialize(
            item=item,
            doc_serializer=doc_serializer,
            doc=doc,
            **kwargs,
        )
