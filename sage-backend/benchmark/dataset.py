"""Dataset management for benchmark evaluation.

Handles loading, validation, and iteration of benchmark datasets in JSONL format.
"""

import json
from collections.abc import Iterator
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field, field_validator

from utils.logging_config import get_logger

logger = get_logger(__name__)


class ErrorAnnotation(BaseModel):
    """Single error annotation in the dataset.

    Attributes:
        rule_name: Name of the rule that should be triggered
    """

    rule_name: str = Field(
        description="Name of the rule that should be triggered",
    )


class BenchmarkSample(BaseModel):
    """Single sample in the benchmark dataset.

    Attributes:
        id: Unique identifier for the sample
        pdf_path: Path to the PDF file (relative to dataset root)
        thesis_id: Thesis ID in the database (if already uploaded)
        expected_errors: List of expected errors (ground truth)
        metadata: Additional metadata (author, title, etc.)
    """

    id: str = Field(
        description="Unique identifier for the sample",
    )
    pdf_path: str = Field(
        description="Path to the PDF file (relative to dataset root)",
    )
    expected_errors: list[ErrorAnnotation] = Field(
        description="List of expected errors (ground truth)",
    )
    metadata: dict[str, Any] = Field(
        default_factory=dict,
        description="Additional metadata about the sample",
    )

    @field_validator("pdf_path")
    @classmethod
    def validate_pdf_extension(cls, v: str) -> str:
        """Validate that the file has .pdf extension."""
        if not v.lower().endswith(".pdf"):
            msg = f"File must be a PDF: {v}"
            raise ValueError(msg)
        return v


class BenchmarkDataset:
    """Dataset loader and manager for benchmark evaluation.

    Supports JSONL format where each line is a JSON object representing
    a single benchmark sample.

    Example JSONL format:
        {"id": "sample_001", "pdf_path": "papers/thesis_01.pdf",
         "expected_errors": [{"rule_name": "公式必須編號", "location": "第二章"}]}
    """

    def __init__(
        self,
        dataset_path: str | Path,
        dataset_root: str | Path | None = None,
    ):
        """Initialize the dataset.

        Args:
            dataset_path: Path to the JSONL dataset file
            dataset_root: Root directory for resolving relative PDF paths.
                         If None, uses the parent directory of dataset_path.
        """
        self.dataset_path = Path(dataset_path)
        self.dataset_root = (
            Path(dataset_root) if dataset_root else self.dataset_path.parent
        )
        self.samples: list[BenchmarkSample] = []
        self._load_dataset()

    def _load_dataset(self) -> None:
        """Load and validate the dataset from JSONL file."""
        if not self.dataset_path.exists():
            msg = f"Dataset file not found: {self.dataset_path}"
            raise FileNotFoundError(msg)

        logger.debug(
            "benchmark_dataset_loading_started",
            dataset_path=str(self.dataset_path),
        )

        line_num = 0
        try:
            with self.dataset_path.open("r", encoding="utf-8") as f:
                for line_num, raw_line in enumerate(f, start=1):
                    line = raw_line.strip()
                    if not line:  # Skip empty lines
                        continue

                    try:
                        data = json.loads(line)
                        sample = BenchmarkSample(**data)
                        self.samples.append(sample)
                    except json.JSONDecodeError as e:
                        logger.warning(
                            "benchmark_invalid_json_in_dataset",
                            line_number=line_num,
                            error=str(e),
                        )
                    except Exception as e:
                        logger.warning(
                            "benchmark_invalid_sample_in_dataset",
                            line_number=line_num,
                            error=str(e),
                        )

        except Exception as e:
            msg = f"Failed to load dataset: {e}"
            raise ValueError(msg) from e

        if not self.samples:
            msg = f"No valid samples found in dataset: {self.dataset_path}"
            raise ValueError(msg)

        logger.debug(
            "benchmark_dataset_loading_completed",
            dataset_path=str(self.dataset_path),
            samples_count=len(self.samples),
        )

    def __len__(self) -> int:
        """Return the number of samples in the dataset."""
        return len(self.samples)

    def __getitem__(self, idx: int) -> BenchmarkSample:
        """Get a sample by index."""
        return self.samples[idx]

    def __iter__(self) -> Iterator[BenchmarkSample]:
        """Iterate over samples in the dataset."""
        return iter(self.samples)

    def get_absolute_pdf_path(self, sample: BenchmarkSample) -> Path:
        """Resolve the absolute path to a sample's PDF file.

        Args:
            sample: The benchmark sample

        Returns:
            Absolute path to the PDF file

        Raises:
            FileNotFoundError: If the PDF file doesn't exist
        """
        pdf_path = self.dataset_root / sample.pdf_path

        if not pdf_path.exists():
            msg = f"PDF file not found: {pdf_path} (from sample {sample.id})"
            raise FileNotFoundError(msg)

        return pdf_path

    def get_all_rule_names(self) -> set[str]:
        """Get all unique rule names in the dataset.

        Returns:
            Set of all rule names that appear in expected errors
        """
        rule_names = set()
        for sample in self.samples:
            for error in sample.expected_errors:
                rule_names.add(error.rule_name)
        return rule_names

    def get_samples_by_rule(self, rule_name: str) -> list[BenchmarkSample]:
        """Get all samples that contain a specific rule in their expected errors.

        Args:
            rule_name: Name of the rule to filter by

        Returns:
            List of samples containing the specified rule
        """
        return [
            sample
            for sample in self.samples
            if any(error.rule_name == rule_name for error in sample.expected_errors)
        ]

    def validate_rule_names(self, valid_rule_names: set[str]) -> None:
        """Validate that all rule names in the dataset are valid.

        Args:
            valid_rule_names: Set of valid rule names from the system

        Raises:
            ValueError: If any invalid rule names are found
        """
        invalid_rules = set()
        samples_with_invalid_rules = []

        for sample in self.samples:
            sample_invalid = set()
            for error in sample.expected_errors:
                if error.rule_name not in valid_rule_names:
                    invalid_rules.add(error.rule_name)
                    sample_invalid.add(error.rule_name)

            if sample_invalid:
                samples_with_invalid_rules.append(
                    (sample.id, sample_invalid),
                )

        if invalid_rules:
            error_msg = (
                f"Invalid rule names found in dataset: {sorted(invalid_rules)}\n"
                f"\nSamples with invalid rules:\n"
            )
            for sample_id, rules in samples_with_invalid_rules:
                error_msg += f"  - {sample_id}: {sorted(rules)}\n"

            error_msg += f"\nValid rule names: {sorted(valid_rule_names)}"

            logger.error(
                "benchmark_invalid_rule_names_found",
                invalid_rules=sorted(invalid_rules),
                affected_samples_count=len(samples_with_invalid_rules),
            )
            raise ValueError(error_msg)

        logger.debug(
            "benchmark_rule_validation_passed",
            validated_rules_count=len(valid_rule_names),
        )

    def calculate_statistics(self) -> dict[str, Any]:
        """Calculate statistics about the dataset.

        Returns:
            Dictionary containing dataset statistics
        """
        total_samples = len(self.samples)
        total_errors = sum(len(sample.expected_errors) for sample in self.samples)
        rule_occurrence_counts: dict[str, int] = {}

        for sample in self.samples:
            for error in sample.expected_errors:
                rule_name = error.rule_name
                rule_occurrence_counts[rule_name] = (
                    rule_occurrence_counts.get(rule_name, 0) + 1
                )

        average_errors_per_sample = (
            total_errors / total_samples if total_samples > 0 else 0
        )

        return {
            "total_samples": total_samples,
            "total_expected_errors": total_errors,
            "avg_errors_per_sample": average_errors_per_sample,
            "unique_rules": len(rule_occurrence_counts),
            "rule_distribution": rule_occurrence_counts,
        }
