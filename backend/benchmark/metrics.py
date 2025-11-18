"""Metrics calculation for benchmark evaluation.

Provides multi-label classification metrics including precision, recall, F1 score,
and various averaging strategies.
"""

from typing import Any

import numpy as np
from sklearn.metrics import (
    classification_report,
    hamming_loss,
    jaccard_score,
)

from utils import logger


class BenchmarkMetrics:
    """Calculate and aggregate metrics for benchmark evaluation.

    Supports multi-label classification metrics for rule-based error detection.
    """

    def __init__(self, rule_names: list[str]):
        """Initialize metrics calculator.

        Args:
            rule_names: List of all possible rule names (label space)
        """
        self.rule_names = sorted(rule_names)
        self.rule_to_idx = {rule: idx for idx, rule in enumerate(self.rule_names)}

    def convert_to_multilabel(
        self,
        detected_rules: list[str],
        expected_rules: list[str],
    ) -> tuple[np.ndarray, np.ndarray]:
        """Convert rule lists to multi-label binary format.

        Args:
            detected_rules: List of detected rule names
            expected_rules: List of expected rule names (ground truth)

        Returns:
            Tuple of (y_pred, y_true) as binary arrays
        """
        y_pred = np.zeros(len(self.rule_names), dtype=int)
        y_true = np.zeros(len(self.rule_names), dtype=int)

        for rule in detected_rules:
            if rule in self.rule_to_idx:
                y_pred[self.rule_to_idx[rule]] = 1
            else:
                logger.warning(f"Unknown rule detected: {rule}")

        for rule in expected_rules:
            if rule in self.rule_to_idx:
                y_true[self.rule_to_idx[rule]] = 1
            else:
                logger.warning(f"Unknown rule in ground truth: {rule}")

        return y_pred, y_true

    def calculate_sample_metrics(
        self,
        detected_rules: list[str],
        expected_rules: list[str],
    ) -> dict[str, float]:
        """Calculate metrics for a single sample.

        Args:
            detected_rules: List of detected rule names
            expected_rules: List of expected rule names

        Returns:
            Dictionary of metrics for this sample
        """
        y_pred, y_true = self.convert_to_multilabel(detected_rules, expected_rules)

        # Calculate basic metrics
        true_positives = np.sum((y_pred == 1) & (y_true == 1))
        false_positives = np.sum((y_pred == 1) & (y_true == 0))
        false_negatives = np.sum((y_pred == 0) & (y_true == 1))
        true_negatives = np.sum((y_pred == 0) & (y_true == 0))

        # Precision, Recall, F1
        precision = (
            true_positives / (true_positives + false_positives)
            if (true_positives + false_positives) > 0
            else 0.0
        )
        recall = (
            true_positives / (true_positives + false_negatives)
            if (true_positives + false_negatives) > 0
            else 0.0
        )
        f1 = (
            2 * (precision * recall) / (precision + recall)
            if (precision + recall) > 0
            else 0.0
        )

        # Jaccard similarity
        intersection = len(set(detected_rules) & set(expected_rules))
        union = len(set(detected_rules) | set(expected_rules))
        jaccard = intersection / union if union > 0 else 0.0

        # Hamming loss
        hamming = np.mean(y_pred != y_true)

        return {
            "precision": precision,
            "recall": recall,
            "f1": f1,
            "jaccard": jaccard,
            "hamming_loss": hamming,
            "true_positives": int(true_positives),
            "false_positives": int(false_positives),
            "false_negatives": int(false_negatives),
            "true_negatives": int(true_negatives),
        }

    def aggregate_metrics(
        self,
        y_true_list: list[np.ndarray],
        y_pred_list: list[np.ndarray],
    ) -> dict[str, Any]:
        """Aggregate metrics across all samples.

        Args:
            y_true_list: List of ground truth binary arrays
            y_pred_list: List of predicted binary arrays

        Returns:
            Dictionary containing aggregated metrics with multiple averaging strategies
        """
        if not y_true_list or not y_pred_list:
            return {}

        # Stack all samples
        y_true = np.vstack(y_true_list)
        y_pred = np.vstack(y_pred_list)

        # Calculate overall metrics
        results = {}

        # Hamming Loss (lower is better)
        results["hamming_loss"] = float(hamming_loss(y_true, y_pred))

        # Jaccard Score (samples average)
        try:
            results["jaccard_score"] = float(
                jaccard_score(y_true, y_pred, average="samples", zero_division=0),
            )
        except (ValueError, ZeroDivisionError) as e:
            logger.warning(f"Failed to calculate jaccard_score: {e}")
            results["jaccard_score"] = 0.0

        # Classification report (per-rule metrics)
        try:
            # Validate input shapes
            if y_true.shape != y_pred.shape:
                msg = f"Shape mismatch: y_true {y_true.shape} vs y_pred {y_pred.shape}"
                raise ValueError(msg)

            report = classification_report(
                y_true,
                y_pred,
                target_names=self.rule_names,
                output_dict=True,
                zero_division=0,
            )
            results["classification_report"] = report

            # Extract macro and micro averages
            results["macro_avg"] = report.get("macro avg", {})
            results["micro_avg"] = report.get("micro avg", {})
            results["weighted_avg"] = report.get("weighted avg", {})

        except (ValueError, KeyError) as e:
            logger.warning(f"Failed to generate classification report: {e}")
            results["classification_report"] = {}

        # Per-rule metrics
        results["per_rule_metrics"] = {}
        for idx, rule_name in enumerate(self.rule_names):
            y_true_rule = y_true[:, idx]
            y_pred_rule = y_pred[:, idx]

            tp = np.sum((y_pred_rule == 1) & (y_true_rule == 1))
            fp = np.sum((y_pred_rule == 1) & (y_true_rule == 0))
            fn = np.sum((y_pred_rule == 0) & (y_true_rule == 1))

            precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
            recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
            f1 = (
                2 * (precision * recall) / (precision + recall)
                if (precision + recall) > 0
                else 0.0
            )

            results["per_rule_metrics"][rule_name] = {
                "precision": float(precision),
                "recall": float(recall),
                "f1": float(f1),
                "support": int(np.sum(y_true_rule)),
                "true_positives": int(tp),
                "false_positives": int(fp),
                "false_negatives": int(fn),
            }

        # Overall confusion matrix (sum of all rules)
        total_tp = sum(
            m["true_positives"] for m in results["per_rule_metrics"].values()
        )
        total_fp = sum(
            m["false_positives"] for m in results["per_rule_metrics"].values()
        )
        total_fn = sum(
            m["false_negatives"] for m in results["per_rule_metrics"].values()
        )

        results["overall"] = {
            "true_positives": total_tp,
            "false_positives": total_fp,
            "false_negatives": total_fn,
            "precision": total_tp / (total_tp + total_fp)
            if (total_tp + total_fp) > 0
            else 0.0,
            "recall": total_tp / (total_tp + total_fn)
            if (total_tp + total_fn) > 0
            else 0.0,
        }

        # Calculate overall F1
        overall_precision = results["overall"]["precision"]
        overall_recall = results["overall"]["recall"]
        results["overall"]["f1"] = (
            2
            * (overall_precision * overall_recall)
            / (overall_precision + overall_recall)
            if (overall_precision + overall_recall) > 0
            else 0.0
        )

        return results
