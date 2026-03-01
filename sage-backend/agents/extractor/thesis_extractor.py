import operator
from dataclasses import dataclass
from typing import Annotated, Any, TypedDict, cast

from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables.config import RunnableConfig
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.runtime import Runtime
from langgraph.types import Send
from langsmith import traceable

from agents.common.providers.factory import ModelFactory
from agents.extractor.exceptions import ThesisDataExtractionError
from agents.extractor.prompts import (
    FULL_EXTRACTION_SYSTEM_PROMPT,
    METADATA_SYSTEM_PROMPT,
    REFERENCES_SYSTEM_PROMPT,
)
from agents.extractor.section_classifier import (
    SectionTag,
    TaggedSection,
    classify_sections,
    split_sections,
)
from models.provider.provider import BaseProviderConfig, ProviderConfig
from models.thesis.author import Author
from models.thesis.extraction import (
    MetadataExtraction,
    ReferencesExtraction,
    ThesisExtraction,
)
from models.thesis.keyword import Keyword
from models.thesis.reference import Reference
from utils.logging_config import get_logger

logger = get_logger(__name__)

CONTENT_PREVIEW_LENGTH = 200


@dataclass
class ExtractionContext:
    provider_config: ProviderConfig


class SectionExtractionState(TypedDict):
    content: str
    sections: list[TaggedSection]
    title: str
    authors: Annotated[list[Author], operator.add]
    keywords: Annotated[list[Keyword], operator.add]
    references: Annotated[list[Reference], operator.add]


class ThesisExtractor:
    def __init__(self) -> None:
        self.__workflow = self.__create_workflow()

    def __create_workflow(
        self,
    ) -> CompiledStateGraph[
        SectionExtractionState,
        ExtractionContext,
        SectionExtractionState,
        SectionExtractionState,
    ]:
        builder = StateGraph(
            SectionExtractionState,
            context_schema=ExtractionContext,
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
        state: SectionExtractionState,
        runtime: Runtime[ExtractionContext],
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
            return {"sections": []}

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
            return {"sections": []}

        return {"sections": tagged}

    def __fan_out(
        self,
        state: SectionExtractionState,
        runtime: Runtime[ExtractionContext],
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
        state: dict[str, Any],
    ) -> dict[str, Any]:
        content = state["content"]
        provider_config = state["provider_config"]

        if not isinstance(provider_config, BaseProviderConfig):
            msg = "Invalid provider_config"
            raise TypeError(msg)

        model = ModelFactory.create_chat_model(config=provider_config)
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
                tags=["thesis_extractor", "metadata"],
                metadata={"content_length": len(content)},
            ),
        )
        extraction = cast("MetadataExtraction", result)

        logger.info(
            "metadata_extraction_completed",
            title=extraction.title,
            authors_count=len(extraction.authors),
            keywords_count=len(extraction.keywords),
        )

        return {
            "title": extraction.title,
            "authors": extraction.authors,
            "keywords": extraction.keywords,
        }

    async def __extract_references(
        self,
        state: dict[str, Any],
    ) -> dict[str, Any]:
        content = state["content"]
        provider_config = state["provider_config"]

        if not isinstance(provider_config, BaseProviderConfig):
            msg = "Invalid provider_config"
            raise TypeError(msg)

        model = ModelFactory.create_chat_model(config=provider_config)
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
                tags=["thesis_extractor", "references"],
                metadata={"content_length": len(content)},
            ),
        )
        extraction = cast("ReferencesExtraction", result)

        logger.info(
            "references_extraction_completed",
            references_count=len(extraction.references),
        )

        return {"references": extraction.references}

    async def __extract_full(
        self,
        state: dict[str, Any],
    ) -> dict[str, Any]:
        content = state["content"]
        provider_config = state["provider_config"]

        if not isinstance(provider_config, BaseProviderConfig):
            msg = "Invalid provider_config"
            raise TypeError(msg)

        model = ModelFactory.create_chat_model(config=provider_config)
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
                tags=["thesis_extractor", "full"],
                metadata={"content_length": len(content)},
            ),
        )
        extraction = cast("ThesisExtraction", result)

        logger.info(
            "full_extraction_completed",
            title=extraction.title,
            authors_count=len(extraction.authors),
            keywords_count=len(extraction.keywords),
            references_count=len(extraction.references),
        )

        return {
            "title": extraction.title,
            "authors": extraction.authors,
            "keywords": extraction.keywords,
            "references": extraction.references,
        }

    @traceable
    async def extract_thesis_data(
        self,
        content: str,
        provider_config: ProviderConfig,
    ) -> ThesisExtraction | None:
        self._validate_input(content)

        logger.info(
            "thesis_extraction_started",
            content_length=len(content),
        )

        try:
            response = await self.__workflow.ainvoke(
                input={
                    "content": content,
                    "sections": [],
                    "title": "",
                    "authors": [],
                    "keywords": [],
                    "references": [],
                },
                context=ExtractionContext(provider_config=provider_config),
                config={
                    "max_concurrency": 3,
                },
            )
        except Exception as e:
            logger.exception(
                "thesis_extraction_failed",
                content_length=len(content),
                error=str(e),
            )
            msg = f"Thesis data extraction failed: {e!s}"
            raise ThesisDataExtractionError(msg) from e

        extraction = ThesisExtraction(
            title=response.get("title", ""),
            authors=response.get("authors", []),
            keywords=response.get("keywords", []),
            references=response.get("references", []),
        )

        logger.info(
            "thesis_extraction_completed",
            title=extraction.title,
            authors_count=len(extraction.authors),
            keywords_count=len(extraction.keywords),
            references_count=len(extraction.references),
        )

        return extraction

    def _validate_input(self, content: str) -> None:
        if not content or not content.strip():
            msg = "Input markdown content cannot be empty"
            raise ValueError(msg)
