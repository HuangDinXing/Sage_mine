from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any, ClassVar

import yaml

if TYPE_CHECKING:
    from schemas import ThesisResponse
    from schemas.user import AffiliationResponse

type MetadataDict = dict[str, str | int | bool | list[str] | list[dict[Any, Any]]]


@dataclass
class RenderContext:
    thesis: ThesisResponse
    renderer: DocumentRenderer
    affiliation: AffiliationResponse


@dataclass
class RenderState:
    content: str
    metadata: MetadataDict = field(default_factory=dict)
    header_includes: list[str] = field(default_factory=list)


class RenderProcessor(ABC):
    @abstractmethod
    def process(self, state: RenderState, context: RenderContext) -> RenderState: ...


class DocumentRenderer(ABC):
    document_class: ClassVar[str] = "article"
    class_options: ClassVar[list[str]] = []

    def render(self, thesis: ThesisResponse, affiliation: AffiliationResponse) -> str:
        context = RenderContext(thesis=thesis, renderer=self, affiliation=affiliation)
        state = RenderState(
            content=thesis.content,
            metadata={
                "documentclass": self.document_class,
                "classoption": self.class_options,
            },
        )

        for processor in self._get_processors():
            state = processor.process(state, context)

        return self._assemble(state)

    def _assemble(self, state: RenderState) -> str:
        header_yaml = ""

        if state.header_includes:
            lines = ["header-includes:", "  - |", "    ```{=latex}"]
            for item in state.header_includes:
                lines.extend(f"    {line}" for line in str(item).splitlines())
            lines.append("    ```")
            header_yaml = "\n".join(lines) + "\n"

        metadata_str = (
            "---\n"
            + yaml.dump(state.metadata, allow_unicode=True, sort_keys=False)
            + header_yaml
            + "---\n"
        )

        return metadata_str + state.content

    @abstractmethod
    def _get_processors(self) -> list[RenderProcessor]: ...
