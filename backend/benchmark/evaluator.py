"""Evaluator for running benchmark tests on MistakesAnalyzer.

Coordinates the evaluation process, including running the analyzer on samples
and collecting results for metrics calculation.
"""

from typing import Any
from uuid import UUID

from agents.mistakes_analysis import MistakesAnalyzer
from benchmark.dataset import BenchmarkSample
from services.thesis_service import ThesisService
from services.upload_thesis_service import UploadThesisService
from utils import logger

# Fixed benchmark user UUID
BENCHMARK_USER_ID = UUID("00000000-0000-0000-0000-000000000001")


class BenchmarkEvaluator:
    """Evaluate MistakesAnalyzer performance on benchmark dataset.

    Handles running the analyzer on samples and collecting results
    for comparison with ground truth.
    """

    def __init__(
        self,
        mistakes_analyzer: MistakesAnalyzer,
        thesis_service: ThesisService,
        upload_thesis_service: UploadThesisService,
    ):
        """Initialize the evaluator.

        Args:
            mistakes_analyzer: Instance of MistakesAnalyzer to evaluate
            thesis_service: Service for thesis operations
            upload_thesis_service: Service for uploading thesis PDFs
        """
        self.mistakes_analyzer = mistakes_analyzer
        self.thesis_service = thesis_service
        self.upload_thesis_service = upload_thesis_service

    async def evaluate_sample(
        self,
        sample: BenchmarkSample,
        dataset_root: str,
    ) -> dict[str, Any]:
        """Evaluate a single sample.

        Args:
            sample: The benchmark sample to evaluate
            dataset_root: Root directory for resolving PDF paths

        Returns:
            Dictionary containing evaluation results for this sample
        """
        from pathlib import Path  # noqa: PLC0415

        from db_config import AsyncSessionFactory  # noqa: PLC0415

        logger.debug(f"Evaluating sample: {sample.id}")

        try:
            # Resolve PDF path
            pdf_path = Path(dataset_root) / sample.pdf_path
            if not pdf_path.exists():
                msg = f"PDF file not found: {pdf_path}"
                raise FileNotFoundError(msg)

            logger.debug(f"Processing PDF: {pdf_path}")

            # Read PDF file
            file_content = pdf_path.read_bytes()

            # Create initial thesis in database
            async with AsyncSessionFactory() as db_session:
                thesis = await self.upload_thesis_service.create_initial_thesis(
                    filename=pdf_path.name,
                    user_id=BENCHMARK_USER_ID,
                    db_session=db_session,
                )
                thesis_id = str(thesis.id)
                await db_session.commit()

            logger.debug(f"Created thesis with ID: {thesis_id}")

            # Process thesis extraction
            await self.upload_thesis_service.process_thesis_extraction(
                filename=pdf_path.name,
                file_content=file_content,
                user_id=BENCHMARK_USER_ID,
                thesis_id=UUID(thesis_id),
            )

            logger.debug(f"Processed thesis extraction for: {thesis_id}")

            # Run mistakes analyzer (returns list of mistakes)
            detected_mistakes = await self.mistakes_analyzer.ainvoke(thesis_id)

            # Extract rule names
            detected_rules = [mistake.rule_type for mistake in detected_mistakes]
            expected_rules = [error.rule_name for error in sample.expected_errors]

            result = {
                "sample_id": sample.id,
                "pdf_path": str(pdf_path),
                "detected_rules": detected_rules,
                "expected_rules": expected_rules,
                "thesis_id": thesis_id,
                "detected_mistakes": [
                    {
                        "rule_type": m.rule_type,
                        "location": m.location,
                        "explanation": m.explanation,
                        "suggestion": m.suggestion,
                    }
                    for m in detected_mistakes
                ],
                "success": True,
                "error": None,
            }

            logger.debug(
                f"Sample {sample.id}: detected {len(detected_rules)} errors, "
                f"expected {len(expected_rules)} errors",
            )

            return result

        except FileNotFoundError as e:
            logger.error(f"PDF file not found for sample {sample.id}: {e}")
            return {
                "sample_id": sample.id,
                "pdf_path": sample.pdf_path,
                "detected_rules": [],
                "expected_rules": [error.rule_name for error in sample.expected_errors],
                "detected_mistakes": [],
                "success": False,
                "error": str(e),
            }
        except Exception as e:
            logger.error(f"Failed to evaluate sample {sample.id}: {e}", exc_info=True)
            return {
                "sample_id": sample.id,
                "pdf_path": sample.pdf_path,
                "detected_rules": [],
                "expected_rules": [error.rule_name for error in sample.expected_errors],
                "detected_mistakes": [],
                "success": False,
                "error": str(e),
            }
