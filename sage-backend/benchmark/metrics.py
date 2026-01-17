from typing import Any

import numpy as np
import numpy.typing as npt
from pydantic import BaseModel, ConfigDict, Field
from sklearn.metrics import (
    classification_report,
    hamming_loss,
    jaccard_score,
    multilabel_confusion_matrix,
)

# ========== Confusion Matrix Components ==========


class ConfusionMatrix(BaseModel):
    """Confusion matrix components for classification."""

    model_config = ConfigDict(frozen=True)

    true_positives: int = 0
    false_positives: int = 0
    false_negatives: int = 0
    true_negatives: int = 0


# ========== Aggregated Metrics Structures ==========


class AggregatedMetrics(BaseModel):
    """Aggregated precision, recall, and F1 metrics."""

    model_config = ConfigDict(frozen=True)

    precision: float = 0.0
    recall: float = 0.0
    f1: float = 0.0


class RuleMetrics(BaseModel):
    """Metrics for a single rule."""

    model_config = ConfigDict(frozen=True)

    precision: float = 0.0
    recall: float = 0.0
    f1: float = 0.0
    support: int = 0
    confusion_matrix: ConfusionMatrix = Field(default_factory=ConfusionMatrix)

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary format with flattened confusion matrix."""
        data = self.model_dump()
        # Flatten confusion matrix for backward compatibility
        cm = data.pop("confusion_matrix")
        data.update(
            {
                "true_positives": cm["true_positives"],
                "false_positives": cm["false_positives"],
                "false_negatives": cm["false_negatives"],
            },
        )
        return data


# ========== Per-Sample Metrics ==========


class SampleMetrics(BaseModel):
    """Metrics for a single sample."""

    model_config = ConfigDict(frozen=True)

    sample_id: str
    precision: float
    recall: float
    f1: float
    jaccard: float
    hamming_loss: float
    confusion_matrix: ConfusionMatrix


class BenchmarkResults(BaseModel):
    """Complete benchmark evaluation results with organized structure."""

    model_config = ConfigDict(frozen=True)

    # Organized aggregated metrics
    overall: AggregatedMetrics = Field(default_factory=AggregatedMetrics)
    macro_average: AggregatedMetrics = Field(default_factory=AggregatedMetrics)
    micro_average: AggregatedMetrics = Field(default_factory=AggregatedMetrics)
    weighted_average: AggregatedMetrics = Field(default_factory=AggregatedMetrics)

    # Additional aggregate metrics
    hamming_loss: float = 0.0
    jaccard_score: float = 0.0
    total_confusion_matrix: ConfusionMatrix = Field(default_factory=ConfusionMatrix)

    # Per-rule and per-sample breakdowns
    per_rule: dict[str, RuleMetrics] = Field(default_factory=dict)
    per_sample: list[SampleMetrics] = Field(default_factory=list)

    # Metadata
    rule_names: list[str] = Field(default_factory=list)
    total_samples: int = 0
    successful_evaluations: int = 0

    # Legacy sklearn report (for compatibility)
    classification_report: dict[str, Any] = Field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary format for JSON serialization.

        Returns:
            Dictionary representation of benchmark results
        """
        # Use Pydantic's model_dump for automatic conversion
        data = self.model_dump()

        # Restructure for backward compatibility
        return {
            "aggregated": {
                "overall": {
                    **data["overall"],
                    "true_positives": data["total_confusion_matrix"]["true_positives"],
                    "false_positives": data["total_confusion_matrix"][
                        "false_positives"
                    ],
                    "false_negatives": data["total_confusion_matrix"][
                        "false_negatives"
                    ],
                },
                "per_rule_metrics": {
                    name: metrics.to_dict() for name, metrics in self.per_rule.items()
                },
                "macro_avg": data["macro_average"],
                "micro_avg": data["micro_average"],
                "weighted_avg": data["weighted_average"],
                "hamming_loss": data["hamming_loss"],
                "jaccard_score": data["jaccard_score"],
                "classification_report": data["classification_report"],
            },
            "per_sample": [
                {
                    "sample_id": sample["sample_id"],
                    "precision": sample["precision"],
                    "recall": sample["recall"],
                    "f1": sample["f1"],
                    "jaccard": sample["jaccard"],
                    "hamming_loss": sample["hamming_loss"],
                    "true_positives": sample["confusion_matrix"]["true_positives"],
                    "false_positives": sample["confusion_matrix"]["false_positives"],
                    "false_negatives": sample["confusion_matrix"]["false_negatives"],
                    "true_negatives": sample["confusion_matrix"]["true_negatives"],
                }
                for sample in data["per_sample"]
            ],
            "rule_names": data["rule_names"],
            "total_samples": data["total_samples"],
            "successful_evaluations": data["successful_evaluations"],
            "failed_evaluations": data["total_samples"]
            - data["successful_evaluations"],
        }


class BenchmarkMetrics:
    def __init__(self, rule_names: list[str]):
        self.rule_names = sorted(rule_names)
        self.rule_to_idx = {rule: idx for idx, rule in enumerate(self.rule_names)}

    def compute(
        self,
        detected_rules_list: list[list[str]],
        expected_rules_list: list[list[str]],
        sample_ids: list[str],
    ) -> BenchmarkResults:
        """Compute all metrics from rule lists.

        Args:
            detected_rules_list: List of detected rules for each sample
            expected_rules_list: List of expected rules for each sample
            sample_ids: List of sample IDs

        Returns:
            BenchmarkResults object with all computed metrics
        """
        if not detected_rules_list or not expected_rules_list:
            return BenchmarkResults(
                rule_names=self.rule_names,
                total_samples=0,
                successful_evaluations=0,
            )

        # Convert to binary format
        num_samples = len(detected_rules_list)
        num_labels = len(self.rule_names)
        predictions_binary = np.zeros((num_samples, num_labels), dtype=int)
        ground_truth_binary = np.zeros((num_samples, num_labels), dtype=int)

        for sample_idx, (detected, expected) in enumerate(
            zip(detected_rules_list, expected_rules_list, strict=True),
        ):
            for rule in detected:
                if rule in self.rule_to_idx:
                    predictions_binary[sample_idx, self.rule_to_idx[rule]] = 1
            for rule in expected:
                if rule in self.rule_to_idx:
                    ground_truth_binary[sample_idx, self.rule_to_idx[rule]] = 1

        # Calculate per-sample metrics
        per_sample_metrics = self._compute_per_sample_metrics(
            predictions_binary,
            ground_truth_binary,
            sample_ids,
        )

        # Calculate aggregated metrics
        sklearn_report = classification_report(
            ground_truth_binary,
            predictions_binary,
            target_names=self.rule_names,
            output_dict=True,
            zero_division=0,
        )

        per_rule_metrics = self._compute_per_rule_metrics(
            predictions_binary,
            ground_truth_binary,
            sklearn_report,
        )

        # Extract averaging metrics
        micro_avg_data = sklearn_report.get("micro avg", {})
        macro_avg_data = sklearn_report.get("macro avg", {})
        weighted_avg_data = sklearn_report.get("weighted avg", {})

        # Calculate total confusion matrix
        total_true_positives = sum(
            metrics.confusion_matrix.true_positives
            for metrics in per_rule_metrics.values()
        )
        total_false_positives = sum(
            metrics.confusion_matrix.false_positives
            for metrics in per_rule_metrics.values()
        )
        total_false_negatives = sum(
            metrics.confusion_matrix.false_negatives
            for metrics in per_rule_metrics.values()
        )

        return BenchmarkResults(
            overall=AggregatedMetrics(
                precision=float(micro_avg_data.get("precision", 0.0)),
                recall=float(micro_avg_data.get("recall", 0.0)),
                f1=float(micro_avg_data.get("f1-score", 0.0)),
            ),
            macro_average=AggregatedMetrics(
                precision=float(macro_avg_data.get("precision", 0.0)),
                recall=float(macro_avg_data.get("recall", 0.0)),
                f1=float(macro_avg_data.get("f1-score", 0.0)),
            ),
            micro_average=AggregatedMetrics(
                precision=float(micro_avg_data.get("precision", 0.0)),
                recall=float(micro_avg_data.get("recall", 0.0)),
                f1=float(micro_avg_data.get("f1-score", 0.0)),
            ),
            weighted_average=AggregatedMetrics(
                precision=float(weighted_avg_data.get("precision", 0.0)),
                recall=float(weighted_avg_data.get("recall", 0.0)),
                f1=float(weighted_avg_data.get("f1-score", 0.0)),
            ),
            hamming_loss=float(
                hamming_loss(ground_truth_binary, predictions_binary),
            ),
            jaccard_score=float(
                jaccard_score(
                    ground_truth_binary,
                    predictions_binary,
                    average="samples",
                    zero_division=0,
                ),
            ),
            total_confusion_matrix=ConfusionMatrix(
                true_positives=total_true_positives,
                false_positives=total_false_positives,
                false_negatives=total_false_negatives,
            ),
            per_rule=per_rule_metrics,
            per_sample=per_sample_metrics,
            classification_report=sklearn_report,
            rule_names=self.rule_names,
            total_samples=len(sample_ids),
            successful_evaluations=len(sample_ids),
        )

    def _compute_per_sample_metrics(
        self,
        predictions_binary: npt.NDArray[Any],
        ground_truth_binary: npt.NDArray[Any],
        sample_ids: list[str],
    ) -> list[SampleMetrics]:
        """Calculate metrics for each individual sample.

        Args:
            predictions_binary: Binary prediction matrix
            ground_truth_binary: Binary ground truth matrix
            sample_ids: List of sample identifiers

        Returns:
            List of SampleMetrics for each sample
        """
        per_sample_metrics = []

        for sample_idx, sample_id in enumerate(sample_ids):
            predictions_sample = predictions_binary[sample_idx : sample_idx + 1]
            ground_truth_sample = ground_truth_binary[sample_idx : sample_idx + 1]

            confusion_matrices = multilabel_confusion_matrix(
                ground_truth_sample,
                predictions_sample,
            )
            true_negatives, false_positives, false_negatives, true_positives = (
                confusion_matrices.sum(axis=0).ravel()
            )

            sample_report = classification_report(
                ground_truth_sample,
                predictions_sample,
                output_dict=True,
                zero_division=0,
            )
            samples_avg = sample_report.get("samples avg", {})

            per_sample_metrics.append(
                SampleMetrics(
                    sample_id=sample_id,
                    precision=float(samples_avg.get("precision", 0.0)),
                    recall=float(samples_avg.get("recall", 0.0)),
                    f1=float(samples_avg.get("f1-score", 0.0)),
                    jaccard=float(
                        jaccard_score(
                            ground_truth_sample,
                            predictions_sample,
                            average="samples",
                            zero_division=0,
                        ),
                    ),
                    hamming_loss=float(
                        hamming_loss(ground_truth_sample, predictions_sample),
                    ),
                    confusion_matrix=ConfusionMatrix(
                        true_positives=int(true_positives),
                        false_positives=int(false_positives),
                        false_negatives=int(false_negatives),
                        true_negatives=int(true_negatives),
                    ),
                ),
            )

        return per_sample_metrics

    def _compute_per_rule_metrics(
        self,
        predictions_binary: npt.NDArray[Any],
        ground_truth_binary: npt.NDArray[Any],
        sklearn_report: dict[str, Any],
    ) -> dict[str, RuleMetrics]:
        """Calculate metrics for each individual rule.

        Args:
            predictions_binary: Binary prediction matrix
            ground_truth_binary: Binary ground truth matrix
            sklearn_report: Classification report from sklearn

        Returns:
            Dictionary mapping rule names to RuleMetrics
        """
        confusion_matrices = multilabel_confusion_matrix(
            ground_truth_binary,
            predictions_binary,
        )
        per_rule_metrics = {}

        for rule_idx, rule_name in enumerate(self.rule_names):
            if rule_name in sklearn_report:
                true_negatives, false_positives, false_negatives, true_positives = (
                    confusion_matrices[rule_idx].ravel()
                )
                rule_data = sklearn_report[rule_name]

                per_rule_metrics[rule_name] = RuleMetrics(
                    precision=float(rule_data.get("precision", 0.0)),
                    recall=float(rule_data.get("recall", 0.0)),
                    f1=float(rule_data.get("f1-score", 0.0)),
                    support=int(rule_data.get("support", 0)),
                    confusion_matrix=ConfusionMatrix(
                        true_positives=int(true_positives),
                        false_positives=int(false_positives),
                        false_negatives=int(false_negatives),
                        true_negatives=int(true_negatives),
                    ),
                )

        return per_rule_metrics
