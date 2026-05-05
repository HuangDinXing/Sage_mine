import asyncio
import base64
from pathlib import Path

import structlog
from langchain_core.messages import HumanMessage, SystemMessage
from pydantic import BaseModel, Field

from agents.review.prompts import PURE_LLM_REVIEWER_PROMPT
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


class _PureLLMIssue(BaseModel):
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


class _PureLLMReviewResponse(BaseModel):
    issues: list[_PureLLMIssue] = Field(
        description="List of review issues found, or empty if none.",
    )


class PureLLMReviewer:
    def __init__(self, config: Config) -> None:
        self._config = config

    def _build_messages(
        self,
        rules: list[Rule],
        thesis: ThesisResponse,
        user_config: UserConfigResponse,
    ) -> list[SystemMessage | HumanMessage]:
        rules_text = "<rules>\n" + rules_to_string(rules) + "\n</rules>"

        language_label = _resolve_language_label(user_config.language)

        system_content = PURE_LLM_REVIEWER_PROMPT.format(language_label=language_label)
        system = SystemMessage(content=system_content)

        pdf_path = thesis.absolute_pdf_path

        if pdf_path is not None and Path(pdf_path).is_file():
            logger.info("pure_llm_review_using_pdf", thesis_id=str(thesis.id))

            with Path(pdf_path).open("rb") as f:
                pdf_data = base64.standard_b64encode(f.read()).decode("utf-8")

            human = HumanMessage(
                content=[
                    {"type": "text", "text": rules_text},
                    {
                        "type": "media",
                        "mime_type": "application/pdf",
                        "data": pdf_data,
                    },
                ],
            )
        else:
            thesis_context = f"<thesis>\n{thesis.content}\n</thesis>"
            human = HumanMessage(content=f"{rules_text}\n\n{thesis_context}")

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
            "pure_llm_review_started",
            thesis_id=str(thesis.id),
            user_id=str(user_config.user_id),
            rules_count=len(rules),
        )

        if user_config.provider_config is None:
            logger.warning(
                "pure_llm_review_skipped_no_provider",
                thesis_id=str(thesis.id),
            )
            return []

        model = ModelFactory.create_chat_model(
            config=user_config.provider_config,
            size="large",
            timeout=self._config.rule_analysis_timeout,
        )
        structured_llm = model.with_structured_output(_PureLLMReviewResponse)

        title_label = thesis.title[:80]

        messages = self._build_messages(rules, thesis, user_config)

        try:
            raw = await asyncio.wait_for(
                structured_llm.ainvoke(
                    messages,
                    config={
                        "run_name": f"PureLLMReview: {title_label}",
                        "tags": [f"thesis:{title_label}"],
                        "metadata": {
                            "thesis_id": str(thesis.id),
                            "thesis_title": thesis.title,
                            "user_id": str(user_config.user_id),
                            "language": user_config.language.value,
                            "rules_count": len(rules),
                            "reviewer": "pure_llm",
                        },
                    },
                ),
                timeout=self._config.rule_analysis_timeout,
            )
            result: _PureLLMReviewResponse = raw  # type: ignore[assignment]
        except TimeoutError:
            logger.warning(
                "pure_llm_review_timeout",
                thesis_id=str(thesis.id),
                timeout=self._config.rule_analysis_timeout,
            )
            return []
        except Exception:
            logger.exception("pure_llm_review_failed", thesis_id=str(thesis.id))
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
            "pure_llm_review_completed",
            thesis_id=str(thesis.id),
            user_id=str(user_config.user_id),
            issues_found=len(issues),
        )

        return issues
