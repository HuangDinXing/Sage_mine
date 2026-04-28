from typing import Any, cast

import structlog
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables.config import RunnableConfig
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.runtime import Runtime
from langgraph.types import Send
from langsmith import traceable

from agents.common.providers.factory import ModelFactory
from agents.parser.exceptions import ThesisParsingError
from agents.parser.prompts import (
    FULL_EXTRACTION_SYSTEM_PROMPT,
    METADATA_SYSTEM_PROMPT,
    REFERENCES_SYSTEM_PROMPT,
)
from agents.parser.schemas import (
    MetadataExtraction,
    ReferencesExtraction,
    SectionTag,
    ThesisExtraction,
)
from agents.parser.section_classifier import (
    classify_sections,
    split_sections,
)
from agents.parser.state import ParseNodeState, ParserContext, SectionParseState
from schemas.provider.provider import ProviderConfig
from schemas.thesis.thesis import Thesis

logger = structlog.get_logger()


class ThesisParser:
    def __init__(self) -> None:
        self.__workflow = self.__create_workflow()

    def __create_workflow(
        self,
    ) -> CompiledStateGraph[
        SectionParseState,
        ParserContext,
        SectionParseState,
        SectionParseState,
    ]:
        builder = StateGraph(
            SectionParseState,
            context_schema=ParserContext,
        )

        builder.add_node("split_and_classify", self.__split_and_classify)
        builder.add_node("extract_metadata", self.__extract_metadata)
        builder.add_node("extract_references", self.__extract_references)
        builder.add_node("extract_full", self.__extract_full)

        builder.add_edge(START, "split_and_classify")
        builder.add_conditional_edges("split_and_classify", self.__fan_out)
        builder.add_edge("extract_metadata", END)
        builder.add_edge("extract_references", END)
        builder.add_edge("extract_full", END)

        return builder.compile()  # type: ignore[return-value]

    async def __split_and_classify(
        self,
        state: SectionParseState,
        runtime: Runtime[ParserContext],
    ) -> dict[str, Any]:
        content = state["content"]
        sections = split_sections(content)

        logger.info(
            "sections_split",
            sections_count=len(sections),
            content_length=len(content),
        )

        if len(sections) <= 1:
            logger.info("single_section_fallback", sections_count=len(sections))
            return {"sections": [], "acknowledgement": ""}

        try:
            tagged = await classify_sections(
                sections,
                runtime.context.provider_config,
            )
        except Exception:
            logger.exception("section_classification_failed")

            logger.warning(
                "section_classification_failed_fallback",
                sections_count=len(sections),
            )
            return {"sections": [], "acknowledgement": ""}

        ack_sections = [s for s in tagged if s.tag == SectionTag.ACKNOWLEDGEMENT]
        acknowledgement = "\n\n".join(_strip_heading(s.content) for s in ack_sections)

        return {"sections": tagged, "acknowledgement": acknowledgement}

    def __fan_out(
        self,
        state: SectionParseState,
        runtime: Runtime[ParserContext],
    ) -> list[Send]:
        sections = state.get("sections", [])
        metadata = [s for s in sections if s.tag == SectionTag.METADATA]
        references = [s for s in sections if s.tag == SectionTag.REFERENCES]

        if metadata and references:
            combined_md = "\n\n".join(s.content for s in metadata)
            combined_ref = "\n\n".join(s.content for s in references)

            logger.info(
                "split_extraction_mode",
                metadata_length=len(combined_md),
                references_length=len(combined_ref),
                original_length=len(state["content"]),
            )

            return [
                Send(
                    "extract_metadata",
                    {
                        "content": combined_md,
                        "provider_config": runtime.context.provider_config,
                    },
                ),
                Send(
                    "extract_references",
                    {
                        "content": combined_ref,
                        "provider_config": runtime.context.provider_config,
                    },
                ),
            ]

        logger.info(
            "fallback_full_extraction",
            metadata_found=bool(metadata),
            references_found=bool(references),
        )

        return [
            Send(
                "extract_full",
                {
                    "content": state["content"],
                    "provider_config": runtime.context.provider_config,
                },
            ),
        ]

    async def __extract_metadata(
        self,
        state: ParseNodeState,
    ) -> dict[str, Any]:
        content = state["content"]
        provider_config = state["provider_config"]

        try:
            model = ModelFactory.create_chat_model(
                config=provider_config,
                size="small",
            )
            structured_llm = model.with_structured_output(MetadataExtraction)

            prompt = ChatPromptTemplate.from_messages(
                [
                    ("system", METADATA_SYSTEM_PROMPT),
                    ("human", "以下是論文的前言區域內容：\n\n{content}"),
                ],
            )

            chain = (prompt | structured_llm).with_retry(
                stop_after_attempt=3,
                wait_exponential_jitter=True,
            )

            result = await chain.ainvoke(
                {"content": content},
                config=RunnableConfig(
                    tags=["thesis_parser", "metadata"],
                    metadata={"content_length": len(content)},
                ),
            )
            extraction = cast("MetadataExtraction", result)
        except Exception:
            logger.exception(
                "metadata_extraction_failed",
                content_length=len(content),
            )
            return {
                "title": "",
                "abstract": "",
                "authors": [],
                "keywords": [],
            }

        logger.info(
            "metadata_extraction_completed",
            title=extraction.title,
            abstract_length=len(extraction.abstract),
            authors_count=len(extraction.authors),
            keywords_count=len(extraction.keywords),
        )

        return {
            "title": extraction.title,
            "abstract": extraction.abstract,
            "authors": extraction.authors,
            "keywords": extraction.keywords,
        }

    async def __extract_references(
        self,
        state: ParseNodeState,
    ) -> dict[str, Any]:
        content = state["content"]
        provider_config = state["provider_config"]

        try:
            model = ModelFactory.create_chat_model(
                config=provider_config,
                size="small",
            )
            structured_llm = model.with_structured_output(ReferencesExtraction)

            prompt = ChatPromptTemplate.from_messages(
                [
                    ("system", REFERENCES_SYSTEM_PROMPT),
                    ("human", "以下是論文的參考文獻章節內容：\n\n{content}"),
                ],
            )

            chain = (prompt | structured_llm).with_retry(
                stop_after_attempt=3,
                wait_exponential_jitter=True,
            )

            result = await chain.ainvoke(
                {"content": content},
                config=RunnableConfig(
                    tags=["thesis_parser", "references"],
                    metadata={"content_length": len(content)},
                ),
            )
            extraction = cast("ReferencesExtraction", result)
        except Exception:
            logger.exception(
                "references_extraction_failed",
                content_length=len(content),
            )
            return {"references": []}

        logger.info(
            "references_extraction_completed",
            references_count=len(extraction.references),
        )

        return {"references": extraction.references}

    async def __extract_full(
        self,
        state: ParseNodeState,
    ) -> dict[str, Any]:
        content = state["content"]
        provider_config = state["provider_config"]

        try:
            model = ModelFactory.create_chat_model(
                config=provider_config,
                size="large",
            )
            structured_llm = model.with_structured_output(ThesisExtraction)

            prompt = ChatPromptTemplate.from_messages(
                [
                    ("system", FULL_EXTRACTION_SYSTEM_PROMPT),
                    ("human", "內容如下：\n\n{content}"),
                ],
            )

            chain = (prompt | structured_llm).with_retry(
                stop_after_attempt=3,
                wait_exponential_jitter=True,
            )

            result = await chain.ainvoke(
                {"content": content},
                config=RunnableConfig(
                    tags=["thesis_parser", "full"],
                    metadata={"content_length": len(content)},
                ),
            )
            extraction = cast("ThesisExtraction", result)
        except Exception:
            logger.exception(
                "full_extraction_failed",
                content_length=len(content),
            )
            return {
                "title": "",
                "abstract": "",
                "acknowledgement": "",
                "authors": [],
                "keywords": [],
                "references": [],
            }

        logger.info(
            "full_extraction_completed",
            title=extraction.title,
            abstract_length=len(extraction.abstract),
            acknowledgement_length=len(extraction.acknowledgement),
            authors_count=len(extraction.authors),
            keywords_count=len(extraction.keywords),
            references_count=len(extraction.references),
        )

        return {
            "title": extraction.title,
            "abstract": extraction.abstract,
            "acknowledgement": extraction.acknowledgement,
            "authors": extraction.authors,
            "keywords": extraction.keywords,
            "references": extraction.references,
        }

    @traceable
    async def parse(
        self,
        content: str,
        provider_config: ProviderConfig,
    ) -> Thesis | None:
        self._validate_input(content)

        logger.info(
            "thesis_parsing_started",
            content_length=len(content),
        )

        try:
            response = await self.__workflow.ainvoke(
                input={
                    "content": content,
                    "sections": [],
                    "title": "",
                    "abstract": "",
                    "acknowledgement": "",
                    "authors": [],
                    "keywords": [],
                    "references": [],
                },
                context=ParserContext(provider_config=provider_config),
                config={
                    "max_concurrency": 3,
                },
            )
        except Exception as e:
            logger.exception(
                "thesis_parsing_failed",
                content_length=len(content),
                error=str(e),
            )
            msg = f"Thesis parsing failed: {e!s}"
            raise ThesisParsingError(msg) from e

        thesis = Thesis(
            title=response.get("title", ""),
            content=content,
            abstract=response.get("abstract", ""),
            acknowledgement=response.get("acknowledgement", ""),
            authors=response.get("authors", []),
            keywords=response.get("keywords", []),
            references=response.get("references", []),
        )

        logger.info(
            "thesis_parsing_completed",
            title=thesis.title,
            abstract_length=len(thesis.abstract),
            acknowledgement_length=len(thesis.acknowledgement),
            authors_count=len(thesis.authors),
            keywords_count=len(thesis.keywords),
            references_count=len(thesis.references),
        )

        return thesis

    def _validate_input(self, content: str) -> None:
        if not content or not content.strip():
            msg = "Input markdown content cannot be empty"
            raise ValueError(msg)


def _strip_heading(content: str) -> str:
    """Remove the leading markdown heading line from section content."""
    lines = content.split("\n", 1)
    if lines[0].strip().startswith("#"):
        return lines[1].strip() if len(lines) > 1 else ""
    return content
