"""Unit tests for BenchmarkMetrics."""

import numpy as np
import pytest

from benchmark.metrics import BenchmarkMetrics


class TestBenchmarkMetrics:
    """Test suite for BenchmarkMetrics."""

    @pytest.fixture
    def metrics_calculator(self):
        """Create a metrics calculator with sample rules."""
        return BenchmarkMetrics(
            rule_names=["字體格式", "圖片格式", "數學公式格式"],
        )

    def test_initialization(self):
        """Test metrics calculator initialization."""
        rules = ["Rule A", "Rule B", "Rule C"]
        calc = BenchmarkMetrics(rules)

        assert len(calc.rule_names) == 3
        assert calc.rule_names == sorted(rules)
        assert all(rule in calc.rule_to_idx for rule in rules)

    def test_convert_to_multilabel_basic(self, metrics_calculator):
        """Test basic multi-label conversion."""
        detected = ["字體格式", "圖片格式"]
        expected = ["字體格式", "數學公式格式"]

        y_pred, y_true = metrics_calculator.convert_to_multilabel(detected, expected)

        # Rules are sorted: ['圖片格式', '字體格式', '數學公式格式']
        # 圖片格式 (index 0): detected=1, expected=0
        # 字體格式 (index 1): detected=1, expected=1
        # 數學公式格式 (index 2): detected=0, expected=1
        assert y_pred.tolist() == [1, 1, 0]
        assert y_true.tolist() == [0, 1, 1]

    def test_convert_to_multilabel_empty(self, metrics_calculator):
        """Test multi-label conversion with empty inputs."""
        y_pred, y_true = metrics_calculator.convert_to_multilabel([], [])

        assert y_pred.tolist() == [0, 0, 0]
        assert y_true.tolist() == [0, 0, 0]

    def test_convert_to_multilabel_unknown_rule(self, metrics_calculator):
        """Test handling of unknown rule names."""
        detected = ["字體格式", "未知規則"]
        expected = ["字體格式"]

        # Should log warning but not fail
        y_pred, y_true = metrics_calculator.convert_to_multilabel(detected, expected)

        # Unknown rule should be ignored, rules sorted: ['圖片格式', '字體格式', '數學公式格式']
        assert np.sum(y_pred) == 1  # Only 字體格式 counted
        assert y_pred.tolist() == [0, 1, 0]  # 字體格式 at index 1

    def test_calculate_sample_metrics_perfect(self, metrics_calculator):
        """Test metrics calculation with perfect prediction."""
        detected = ["字體格式", "圖片格式"]
        expected = ["字體格式", "圖片格式"]

        metrics = metrics_calculator.calculate_sample_metrics(detected, expected)

        assert metrics["precision"] == 1.0
        assert metrics["recall"] == 1.0
        assert metrics["f1"] == 1.0
        assert metrics["jaccard"] == 1.0
        assert metrics["hamming_loss"] == 0.0
        assert metrics["true_positives"] == 2
        assert metrics["false_positives"] == 0
        assert metrics["false_negatives"] == 0

    def test_calculate_sample_metrics_no_detection(self, metrics_calculator):
        """Test metrics when nothing is detected."""
        detected = []
        expected = ["字體格式", "圖片格式"]

        metrics = metrics_calculator.calculate_sample_metrics(detected, expected)

        assert metrics["precision"] == 0.0
        assert metrics["recall"] == 0.0
        assert metrics["f1"] == 0.0
        assert metrics["true_positives"] == 0
        assert metrics["false_negatives"] == 2

    def test_calculate_sample_metrics_all_false_positives(self, metrics_calculator):
        """Test metrics with only false positives."""
        detected = ["字體格式", "圖片格式"]
        expected = []

        metrics = metrics_calculator.calculate_sample_metrics(detected, expected)

        assert metrics["precision"] == 0.0
        assert metrics["recall"] == 0.0
        assert metrics["f1"] == 0.0
        assert metrics["false_positives"] == 2
        assert metrics["true_positives"] == 0

    def test_calculate_sample_metrics_partial(self, metrics_calculator):
        """Test metrics with partial match."""
        detected = ["字體格式", "圖片格式"]
        expected = ["字體格式", "數學公式格式"]

        metrics = metrics_calculator.calculate_sample_metrics(detected, expected)

        # TP=1 (字體格式), FP=1 (圖片格式), FN=1 (數學公式格式)
        assert metrics["true_positives"] == 1
        assert metrics["false_positives"] == 1
        assert metrics["false_negatives"] == 1
        assert metrics["precision"] == 0.5  # 1/(1+1)
        assert metrics["recall"] == 0.5  # 1/(1+1)
        assert pytest.approx(metrics["f1"], 0.01) == 0.5

    def test_calculate_sample_metrics_jaccard(self, metrics_calculator):
        """Test Jaccard similarity calculation."""
        detected = ["字體格式", "圖片格式"]
        expected = ["字體格式", "數學公式格式"]

        metrics = metrics_calculator.calculate_sample_metrics(detected, expected)

        # Intersection: {字體格式} = 1
        # Union: {字體格式, 圖片格式, 數學公式格式} = 3
        # Jaccard = 1/3 ≈ 0.333
        assert pytest.approx(metrics["jaccard"], 0.01) == 0.333

    def test_aggregate_metrics_empty_list(self, metrics_calculator):
        """Test aggregation with empty lists."""
        result = metrics_calculator.aggregate_metrics([], [])
        assert result == {}

    def test_aggregate_metrics_single_sample(self, metrics_calculator):
        """Test aggregation with single sample."""
        y_pred = np.array([[1, 1, 0]])
        y_true = np.array([[1, 0, 1]])

        result = metrics_calculator.aggregate_metrics([y_true[0]], [y_pred[0]])

        assert "hamming_loss" in result
        assert "jaccard_score" in result
        assert "per_rule_metrics" in result
        assert "overall" in result

    def test_aggregate_metrics_multiple_samples(self, metrics_calculator):
        """Test aggregation with multiple samples."""
        y_true = [
            np.array([1, 0, 1]),
            np.array([1, 1, 0]),
            np.array([0, 1, 1]),
        ]
        y_pred = [
            np.array([1, 0, 0]),
            np.array([1, 1, 0]),
            np.array([0, 1, 0]),
        ]

        result = metrics_calculator.aggregate_metrics(y_true, y_pred)

        assert "overall" in result
        assert "per_rule_metrics" in result
        assert "macro_avg" in result
        assert "micro_avg" in result

        # Check overall counts
        overall = result["overall"]
        assert overall["true_positives"] > 0
        assert overall["false_positives"] >= 0
        assert overall["false_negatives"] >= 0
        assert 0 <= overall["precision"] <= 1
        assert 0 <= overall["recall"] <= 1
        assert 0 <= overall["f1"] <= 1

    def test_aggregate_per_rule_metrics(self, metrics_calculator):
        """Test per-rule metrics calculation."""
        # Sample 1: detected=字體格式, expected=字體格式 (TP)
        # Sample 2: detected=圖片格式, expected=圖片格式 (TP)
        y_true = [
            np.array([1, 0, 0]),
            np.array([0, 1, 0]),
        ]
        y_pred = [
            np.array([1, 0, 0]),
            np.array([0, 1, 0]),
        ]

        result = metrics_calculator.aggregate_metrics(y_true, y_pred)
        per_rule = result["per_rule_metrics"]

        # 字體格式: TP=1, FP=0, FN=0
        assert per_rule["字體格式"]["true_positives"] == 1
        assert per_rule["字體格式"]["false_positives"] == 0
        assert per_rule["字體格式"]["false_negatives"] == 0
        assert per_rule["字體格式"]["precision"] == 1.0

        # 圖片格式: TP=1, FP=0, FN=0
        assert per_rule["圖片格式"]["true_positives"] == 1
        assert per_rule["圖片格式"]["precision"] == 1.0

    def test_aggregate_hamming_loss(self, metrics_calculator):
        """Test Hamming loss calculation."""
        # Perfect prediction
        y_true = [np.array([1, 0, 1])]
        y_pred = [np.array([1, 0, 1])]

        result = metrics_calculator.aggregate_metrics(y_true, y_pred)
        assert result["hamming_loss"] == 0.0

        # All wrong
        y_true = [np.array([1, 0, 1])]
        y_pred = [np.array([0, 1, 0])]

        result = metrics_calculator.aggregate_metrics(y_true, y_pred)
        assert result["hamming_loss"] == 1.0

    def test_zero_division_handling(self, metrics_calculator):
        """Test handling of zero division scenarios."""
        # No expected errors, no detected errors
        detected = []
        expected = []

        metrics = metrics_calculator.calculate_sample_metrics(detected, expected)

        # Should handle gracefully without division errors
        assert metrics["precision"] == 0.0
        assert metrics["recall"] == 0.0
        assert metrics["f1"] == 0.0

    def test_metrics_with_all_rules(self):
        """Test metrics when all rules are used."""
        calc = BenchmarkMetrics(["Rule A", "Rule B", "Rule C"])

        detected = ["Rule A", "Rule B", "Rule C"]
        expected = ["Rule A", "Rule B", "Rule C"]

        metrics = calc.calculate_sample_metrics(detected, expected)

        assert metrics["precision"] == 1.0
        assert metrics["recall"] == 1.0
        assert metrics["f1"] == 1.0
        assert metrics["true_positives"] == 3

    def test_metrics_consistency(self, metrics_calculator):
        """Test that metrics are consistent across calls."""
        detected = ["字體格式", "圖片格式"]
        expected = ["字體格式", "數學公式格式"]

        metrics1 = metrics_calculator.calculate_sample_metrics(detected, expected)
        metrics2 = metrics_calculator.calculate_sample_metrics(detected, expected)

        # Should get identical results
        assert metrics1 == metrics2

    def test_f1_score_formula(self, metrics_calculator):
        """Test F1 score calculation formula."""
        detected = ["字體格式"]
        expected = ["字體格式", "圖片格式"]

        metrics = metrics_calculator.calculate_sample_metrics(detected, expected)

        # TP=1, FP=0, FN=1
        # Precision = 1/(1+0) = 1.0
        # Recall = 1/(1+1) = 0.5
        # F1 = 2 * (1.0 * 0.5) / (1.0 + 0.5) = 0.667
        assert metrics["precision"] == 1.0
        assert metrics["recall"] == 0.5
        assert pytest.approx(metrics["f1"], 0.01) == 0.667
