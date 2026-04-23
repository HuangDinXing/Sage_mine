import operator
from dataclasses import dataclass
from typing import Annotated, TypedDict

from agents.parser.section_classifier import TaggedSection
from schemas.provider.provider import ProviderConfig
from schemas.thesis.author import Author
from schemas.thesis.keyword import Keyword
from schemas.thesis.reference import Reference


@dataclass
class ParserContext:
    provider_config: ProviderConfig


class SectionParseState(TypedDict):
    content: str
    sections: list[TaggedSection]
    title: str
    abstract: str
    acknowledgement: str
    authors: Annotated[list[Author], operator.add]
    keywords: Annotated[list[Keyword], operator.add]
    references: Annotated[list[Reference], operator.add]


class ParseNodeState(TypedDict):
    content: str
    provider_config: ProviderConfig
