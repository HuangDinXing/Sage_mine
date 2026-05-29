import asyncio
import base64
from pathlib import Path

import structlog
from langchain_core.messages import HumanMessage, SystemMessage
from pydantic import BaseModel, Field

from agents.review.prompts import (
    LIANG_ADAPTED_BASELINE_REVIEWER_PROMPT,
    LIANG_ADAPTED_BASELINE_USER_PROMPT,
)
from agents.review.rule_parser import parse_rules, rules_to_string
from schemas import Language, Rule
from schemas.review_task import ReviewIssue
from schemas.thesis.thesis import ThesisResponse
from schemas.user.user_config import UserConfigResponse
from utils import Config

logger = structlog.get_logger()

_LANGUAGE_LABEL_MAP = {
    Language.EN: "English (en)",
    Language.ZH_TW: "Traditional Chinese (繁體中文)",
}


def _resolve_language_label(language: Language) -> str:
    return _LANGUAGE_LABEL_MAP.get(language, _LANGUAGE_LABEL_MAP[Language.ZH_TW])


class _LiangAdaptedBaselineIssue(BaseModel):
    rule_type: str = Field(
        title="Rule type",
        description="The exact <name> value of the violated rule, copied verbatim from the <rules> input.",
    )
    location: str = Field(
        title="Issue location",
        description="Semantic path to the violation, broadest to narrowest.",
    )
    explanation: str = Field(
        title="Explanation",
        description="The exact violating text or element, plus one sentence on how it violates.",
    )
    suggestion: str = Field(
        title="Suggestion",
        description="Concrete fix phrased as an imperative.",
    )


class _LiangAdaptedBaselineReviewResponse(BaseModel):
    issues: list[_LiangAdaptedBaselineIssue] = Field(
        description="List of review issues found, or empty if none.",
    )


class LiangAdaptedBaselineReviewer:
    """Liang-adapted single-prompt baseline derived from Liang et al. 2024 (NEJM AI).

    Architecture mirrors :class:`PureLLMReviewer`: one structured LLM call,
    no agents, no tools. The differentiator is the prompt, which preserves
    Liang et al.'s CoT scaffolding and review framework (outline-then-review)
    but adapts the task scope from ML conference review to thesis rule
    compliance audit, and the output format from free-form review outline to
    ReviewIssue-shaped JSON so it can be compared against the multi-agent
    reviewer on the same rule-hit metrics. See
    thesis/references-content/liang2024_baseline_prompt.md for the full
    three-layer (steps / rules / reference-document) adaptation rationale.
    """

    def __init__(self, config: Config) -> None:
        self._config = config

    def _build_messages(
        self,
        rules: list[Rule],
        thesis: ThesisResponse,
        user_config: UserConfigResponse,
    ) -> list[SystemMessage | HumanMessage]:
        language_label = _resolve_language_label(user_config.language)

        system_content = LIANG_ADAPTED_BASELINE_REVIEWER_PROMPT.format(
            language_label=language_label,
        )
        system = SystemMessage(content=system_content)

        user_prompt_text = LIANG_ADAPTED_BASELINE_USER_PROMPT.format(
            title=thesis.title,
            rules=rules_to_string(rules),
        )

        pdf_path = thesis.absolute_pdf_path

        if pdf_path is not None and Path(pdf_path).is_file():
            logger.info(
                "liang_adapted_baseline_review_using_pdf",
                thesis_id=str(thesis.id),
            )

            with Path(pdf_path).open("rb") as f:
                pdf_data = base64.standard_b64encode(f.read()).decode("utf-8")

            human = HumanMessage(
                content=[
                    {"type": "text", "text": user_prompt_text},
                    {
                        "type": "media",
                        "mime_type": "application/pdf",
                        "data": pdf_data,
                    },
                ],
            )
        else:
            thesis_context = f"<thesis>\n{thesis.content}\n</thesis>"
            human = HumanMessage(content=f"{user_prompt_text}\n\n{thesis_context}")

        return [system, human]

    async def ainvoke(
        self,
        thesis: ThesisResponse,
        user_config: UserConfigResponse,
    ) -> list[ReviewIssue]:
        from agents.common.providers.factory import ModelFactory  # noqa: PLC0415

        rules: list[Rule] = (
            user_config.custom_rules if user_config.custom_rules else parse_rules()
        )

        logger.info(
            "liang_adapted_baseline_review_started",
            thesis_id=str(thesis.id),
            user_id=str(user_config.user_id),
            rules_count=len(rules),
        )

        if user_config.provider_config is None:
            logger.warning(
                "liang_adapted_baseline_review_skipped_no_provider",
                thesis_id=str(thesis.id),
            )
            return []

        model = ModelFactory.create_chat_model(
            config=user_config.provider_config,
            size="large",
            timeout=self._config.rule_analysis_timeout,
        )
        structured_llm = model.with_structured_output(
            _LiangAdaptedBaselineReviewResponse,
        )

        title_label = thesis.title[:80]

        messages = self._build_messages(rules, thesis, user_config)

        try:
            raw = await asyncio.wait_for(
                structured_llm.ainvoke(
                    messages,
                    config={
                        "run_name": f"LiangAdaptedBaselineReview: {title_label}",
                        "tags": [f"thesis:{title_label}"],
                        "metadata": {
                            "thesis_id": str(thesis.id),
                            "thesis_title": thesis.title,
                            "user_id": str(user_config.user_id),
                            "language": user_config.language.value,
                            "rules_count": len(rules),
                            "reviewer": "liang_adapted_baseline",
                        },
                    },
                ),
                timeout=self._config.rule_analysis_timeout,
            )
            result: _LiangAdaptedBaselineReviewResponse = raw  # type: ignore[assignment]
        except TimeoutError:
            logger.warning(
                "liang_adapted_baseline_review_timeout",
                thesis_id=str(thesis.id),
                timeout=self._config.rule_analysis_timeout,
            )
            return []
        except Exception:
            logger.exception(
                "liang_adapted_baseline_review_failed",
                thesis_id=str(thesis.id),
            )
            return []

        issues = [
            ReviewIssue(
                rule_type=issue.rule_type,
                location=issue.location,
                explanation=issue.explanation,
                suggestion=issue.suggestion,
            )
            for issue in result.issues
        ]

        logger.info(
            "liang_adapted_baseline_review_completed",
            thesis_id=str(thesis.id),
            user_id=str(user_config.user_id),
            issues_found=len(issues),
        )

        return issues
