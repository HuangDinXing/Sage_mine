from pathlib import Path
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from agents.common.context import AgentContext
from agents.mistakes_analysis.mistakes_analyzer import MistakesAnalyzer
from benchmark.dataset import BenchmarkSample
from models.thesis.thesis import Thesis
from repositories.thesis_repository import ThesisRepository
from services.thesis_service import ThesisService
from services.upload_thesis_service import UploadThesisService
from utils import logger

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

            pdf_file_content = self.__read_pdf_file(pdf_path)

            thesis = await self.__create_thesis_in_database(
                filename=pdf_path.name,
                pdf_path=str(pdf_path),  # Store absolute path for benchmark
            )

            await self.upload_thesis_service.process_thesis_extraction(
                filename=pdf_path.name,
                file_content=pdf_file_content,
                user_id=BENCHMARK_USER_ID,
                thesis_id=thesis.id,
            )

            from containers import ApplicationContainer  # noqa: PLC0415

            container = ApplicationContainer()
            notification = container.notification()
            thesis_vector = container.thesis_vector()

            detected_mistakes = await self.mistakes_analyzer.ainvoke(
                context=AgentContext(
                    client_id="",
                    thesis=thesis,
                    thesis_vector=thesis_vector,
                    notification=notification,
                ),
            )
        except FileNotFoundError as e:
            logger.error(
                "pdf_not_found",
                extra={"sample_id": sample.id, "error": str(e)},
            )
            return self.__build_error_result(sample, str(e))
        except Exception as e:
            logger.error(
                "evaluation_failed",
                extra={"sample_id": sample.id, "error": str(e)},
                exc_info=True,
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

    def __read_pdf_file(self, pdf_path: Path) -> bytes:
        with pdf_path.open("rb") as pdf_file:
            return pdf_file.read()

    async def __create_thesis_in_database(
        self,
        filename: str,
        pdf_path: str | None = None,
    ) -> Thesis:
        from containers import ApplicationContainer  # noqa: PLC0415

        container = ApplicationContainer()
        database = container.database()

        async for db_session in database.get_session():
            thesis = await self.upload_thesis_service.create_initial_thesis(
                filename=filename,
                user_id=BENCHMARK_USER_ID,
                db_session=db_session,
            )

            # Update pdf_path if provided (for benchmark)
            if pdf_path:
                thesis_repository = ThesisRepository(db_session)
                await thesis_repository.update(
                    thesis_id=thesis.id,
                    pdf_path=pdf_path,
                )

        return thesis

    def __build_evaluation_result(
        self,
        sample: BenchmarkSample,
        pdf_path: Path,
        thesis_id: str,
        detected_mistakes: list,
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
