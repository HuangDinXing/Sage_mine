"""Section splitting and LLM-based classification for thesis markdown."""

from dataclasses import dataclass
from enum import Enum
from typing import cast

from langchain_core.prompts import ChatPromptTemplate
from langchain_text_splitters import MarkdownHeaderTextSplitter
from pydantic import BaseModel, Field

from agents.common.providers.factory import ModelFactory
from agents.parser.prompts import CLASSIFICATION_SYSTEM_PROMPT
from models.provider.provider import ProviderConfig
from utils.logging_config import get_logger

logger = get_logger(__name__)

HEADERS_TO_SPLIT_ON: list[tuple[str, str]] = [
    ("#", "Header 1"),
    ("##", "Header 2"),
]

CONTENT_PREVIEW_LENGTH = 80


class SectionTag(str, Enum):
    METADATA = "metadata"
    REFERENCES = "references"
    BODY = "body"
    ACKNOWLEDGEMENT = "acknowledgement"
    OTHER = "other"


@dataclass
class Section:
    """A markdown section produced by header-based splitting."""

    index: int
    heading: str
    level: int
    content: str


@dataclass
class TaggedSection:
    """A section with an LLM-assigned classification tag."""

    tag: SectionTag
    heading: str
    content: str


class ClassifiedSection(BaseModel):
    """Single section classification result from LLM."""

    index: int = Field(description="章節索引（從 0 開始）")
    tag: SectionTag = Field(description="章節分類標籤")


class SectionClassification(BaseModel):
    """LLM batch classification result for all sections."""

    classifications: list[ClassifiedSection] = Field(
        description="每個章節的分類結果",
    )


def split_sections(content: str) -> list[Section]:
    """Split markdown content into sections by H1/H2 headings."""
    splitter = MarkdownHeaderTextSplitter(
        headers_to_split_on=HEADERS_TO_SPLIT_ON,
        strip_headers=False,
    )
    docs = splitter.split_text(content)

    sections: list[Section] = []
    for i, doc in enumerate(docs):
        first_line = doc.page_content.split("\n", 1)[0].strip()
        level = 0
        heading = ""
        if first_line.startswith("#"):
            hashes = len(first_line) - len(first_line.lstrip("#"))
            level = hashes
            heading = first_line.lstrip("#").strip()

        sections.append(
            Section(
                index=i,
                heading=heading,
                level=level,
                content=doc.page_content,
            ),
        )

    return sections


async def classify_sections(
    sections: list[Section],
    provider_config: ProviderConfig,
) -> list[TaggedSection]:
    """Classify sections using a single LLM call with all headings."""
    if not sections:
        return []

    heading_list = _build_heading_list(sections)

    logger.info(
        "section_classification_started",
        sections_count=len(sections),
    )

    tag_map: dict[int, SectionTag] = {}

    if sections:
        model = ModelFactory.create_chat_model(config=provider_config)
        structured_llm = model.with_structured_output(SectionClassification)

        prompt = ChatPromptTemplate.from_messages(
            [
                ("system", CLASSIFICATION_SYSTEM_PROMPT),
                ("human", "以下是論文的章節列表：\n\n{heading_list}"),
            ],
        )

        chain = (
            (prompt | structured_llm)
            .with_retry(
                stop_after_attempt=3,
                wait_exponential_jitter=True,
            )
            .with_config(run_name="classify_sections")
        )

        result = await chain.ainvoke({"heading_list": heading_list})
        classification = cast("SectionClassification", result)

        for c in classification.classifications:
            tag_map[c.index] = c.tag

    tagged = [
        TaggedSection(
            tag=tag_map.get(s.index, SectionTag.BODY),
            heading=s.heading,
            content=s.content,
        )
        for s in sections
    ]

    metadata_count = sum(1 for t in tagged if t.tag == SectionTag.METADATA)
    ref_count = sum(1 for t in tagged if t.tag == SectionTag.REFERENCES)
    body_count = sum(1 for t in tagged if t.tag == SectionTag.BODY)
    ack_count = sum(1 for t in tagged if t.tag == SectionTag.ACKNOWLEDGEMENT)
    other_count = sum(1 for t in tagged if t.tag == SectionTag.OTHER)

    logger.info(
        "section_classification_completed",
        metadata_count=metadata_count,
        references_count=ref_count,
        body_count=body_count,
        acknowledgement_count=ack_count,
        other_count=other_count,
    )

    return tagged


def _build_heading_list(sections: list[Section]) -> str:
    """Build a numbered heading list with content previews for LLM classification."""
    lines: list[str] = []
    for s in sections:
        if s.heading:
            header = f"{s.index}. [H{s.level}] {s.heading}"
        else:
            header = f"{s.index}. [開頭內容（無標題）]"

        preview = _content_preview(s)
        if preview:
            header += f"\n   預覽: {preview}"

        lines.append(header)
    return "\n".join(lines)


def _content_preview(section: Section) -> str:
    """Extract a brief content preview, excluding the heading line itself."""
    text = section.content
    if section.heading:
        # Skip the heading line
        _, _, rest = text.partition("\n")
        text = rest

    # Collapse whitespace and trim
    preview = " ".join(text.split())
    if len(preview) > CONTENT_PREVIEW_LENGTH:
        return preview[:CONTENT_PREVIEW_LENGTH] + "..."
    return preview
