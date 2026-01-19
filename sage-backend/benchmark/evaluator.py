from pathlib import Path
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from agents.common.context import AgentContext
from agents.mistakes_analysis.mistakes_analyzer import MistakesAnalyzer
from agents.mistakes_analysis.models import ThesisMistake
from benchmark.dataset import BenchmarkSample
from models.provider.provider import GoogleProviderConfig
from models.thesis.thesis import ThesisResponse, ThesisUpdateData
from models.user.user_config import Language, UserConfigResponse
from repositories.thesis_repository import ThesisRepository
from services.thesis_service import ThesisService
from services.upload_thesis_service import UploadThesisService
from utils.logging_config import get_logger

logger = get_logger(__name__)

BENCHMARK_USER_ID = UUID("00000000-0000-0000-0000-000000000001")


class DetectedMistake(BaseModel):
    """Represents a detected mistake in a thesis."""

    model_config = ConfigDict(frozen=True)

    rule_type: str
    location: str
    explanation: str
    suggestion: str


class EvaluationResult(BaseModel):
    """Result of evaluating a single benchmark sample."""

    model_config = ConfigDict(frozen=True)

    sample_id: str
    pdf_path: str
    detected_rules: list[str] = Field(default_factory=list)
    expected_rules: list[str] = Field(default_factory=list)
    thesis_id: str | None = None
    detected_mistakes: list[DetectedMistake] = Field(default_factory=list)
    success: bool = True
    error: str | None = None

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return self.model_dump(mode="python")


class BenchmarkEvaluator:
    def __init__(
        self,
        mistakes_analyzer: MistakesAnalyzer,
        thesis_service: ThesisService,
        upload_thesis_service: UploadThesisService,
    ):
        self.mistakes_analyzer = mistakes_analyzer
        self.thesis_service = thesis_service
        self.upload_thesis_service = upload_thesis_service

    async def evaluate_sample(
        self,
        sample: BenchmarkSample,
        dataset_root: str,
    ) -> EvaluationResult:
        try:
            pdf_path = self.__resolve_and_validate_pdf_path(dataset_root, sample)

            thesis = await self.upload_thesis_service.upload(
                file_path=pdf_path,
                user_id=BENCHMARK_USER_ID,
            )

            thesis = await self.__update_thesis_pdf(
                thesis_id=thesis.id,
                pdf_path=pdf_path,
            )

            from containers import ApplicationContainer  # noqa: PLC0415

            container = ApplicationContainer()
            config = container.config()

            detected_mistakes = await self.mistakes_analyzer.ainvoke(
                context=AgentContext(
                    thesis=thesis,
                    user_config=UserConfigResponse(
                        id=UUID("00000000-0000-0000-0000-000000000002"),
                        user_id=BENCHMARK_USER_ID,
                        language=Language.ZH_TW,
                        custom_rules=None,
                        llm_provider_config=GoogleProviderConfig(
                            chat_model=config.medium_llm_model,
                            embedding_model=config.embedding_model,
                            api_key=config.api_key,
                        ),
                        created_at=thesis.created_at,
                        updated_at=thesis.updated_at,
                    ),
                ),
            )
        except FileNotFoundError as e:
            logger.exception(
                "benchmark_pdf_not_found",
                sample_id=sample.id,
                error=str(e),
            )
            return self.__build_error_result(sample, str(e))
        except Exception as e:
            logger.exception(
                "benchmark_evaluation_failed",
                sample_id=sample.id,
                error=str(e),
            )
            return self.__build_error_result(sample, str(e))
        else:
            return self.__build_evaluation_result(
                sample=sample,
                pdf_path=pdf_path,
                thesis_id=str(thesis.id),
                detected_mistakes=detected_mistakes,
            )

    def __resolve_and_validate_pdf_path(
        self,
        dataset_root: str,
        sample: BenchmarkSample,
    ) -> Path:
        pdf_path = Path(dataset_root) / sample.pdf_path
        if not pdf_path.exists():
            msg = f"PDF file not found: {pdf_path}"
            raise FileNotFoundError(msg)
        return pdf_path

    async def __update_thesis_pdf(
        self,
        thesis_id: UUID,
        pdf_path: Path,
    ) -> ThesisResponse:
        from containers import ApplicationContainer  # noqa: PLC0415

        container = ApplicationContainer()
        database = container.database()

        thesis = None

        async with database.get_session() as db_session:
            thesis_repository = ThesisRepository(db_session)
            existing_thesis = await thesis_repository.get_by_id(thesis_id)
            if not existing_thesis:
                msg = f"Thesis {thesis_id} not found"
                raise ValueError(msg)

            thesis = await thesis_repository.update(
                data=ThesisUpdateData(
                    thesis_id=thesis_id,
                    title=existing_thesis.title,
                    content=existing_thesis.content or "",
                    pdf_path=str(pdf_path),
                    authors=[],
                    keywords=[],
                    references=[],
                ),
            )

        return ThesisResponse.model_validate(thesis)

    def __build_evaluation_result(
        self,
        sample: BenchmarkSample,
        pdf_path: Path,
        thesis_id: str,
        detected_mistakes: list[ThesisMistake],
    ) -> EvaluationResult:
        detected_rules = [mistake.rule_type for mistake in detected_mistakes]
        expected_rules = [error.rule_name for error in sample.expected_errors]

        return EvaluationResult(
            sample_id=sample.id,
            pdf_path=str(pdf_path),
            detected_rules=detected_rules,
            expected_rules=expected_rules,
            thesis_id=thesis_id,
            detected_mistakes=[
                DetectedMistake(
                    rule_type=mistake.rule_type,
                    location=mistake.location,
                    explanation=mistake.explanation,
                    suggestion=mistake.suggestion,
                )
                for mistake in detected_mistakes
            ],
            success=True,
            error=None,
        )

    def __build_error_result(
        self,
        sample: BenchmarkSample,
        error_message: str,
    ) -> EvaluationResult:
        return EvaluationResult(
            sample_id=sample.id,
            pdf_path=sample.pdf_path,
            detected_rules=[],
            expected_rules=[error.rule_name for error in sample.expected_errors],
            detected_mistakes=[],
            success=False,
            error=error_message,
        )
