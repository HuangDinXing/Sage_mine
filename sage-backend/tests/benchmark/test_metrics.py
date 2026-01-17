"""Unit tests for BenchmarkMetrics."""

import pytest

from benchmark.metrics import BenchmarkMetrics

# Test constants for metrics
EXPECTED_RULE_COUNT = 3
EXPECTED_TRUE_POSITIVES = 2
EXPECTED_FALSE_NEGATIVES = 2
EXPECTED_FALSE_POSITIVES = 2
EXPECTED_TOTAL_TP_PERFECT = 3
EXPECTED_PRECISION_HALF = 0.5
EXPECTED_RECALL_HALF = 0.5
EXPECTED_F1_HALF = 0.5
EXPECTED_JACCARD_THIRD = 0.333
EXPECTED_HAMMING_LOSS_TWO_THIRDS = 0.667
EXPECTED_F1_TWO_THIRDS = 0.667
EXPECTED_CONFUSION_MATRIX_ONE = 1
LARGE_RULE_COUNT = 100
LARGE_RULE_HALF = 50
EXPECTED_PRECISION_TOLERANCE = 0.01


class TestBenchmarkMetrics:
    """Test suite for BenchmarkMetrics."""

    @pytest.fixture
    def metrics_calculator(self) -> BenchmarkMetrics:
        """Create a metrics calculator with sample rules."""
        return BenchmarkMetrics(
            rule_names=["字體格式", "圖片格式", "數學公式格式"],
        )

    def test_initialization(self) -> None:
        """Test metrics calculator initialization."""
        rules = ["Rule A", "Rule B", "Rule C"]
        calc = BenchmarkMetrics(rules)

        assert len(calc.rule_names) == EXPECTED_RULE_COUNT
        assert calc.rule_names == sorted(rules)
        assert all(rule in calc.rule_to_idx for rule in rules)

    def test_convert_to_multilabel_basic(
        self,
        metrics_calculator: BenchmarkMetrics,
    ) -> None:
        """Test basic multi-label conversion via compute method."""
        detected_list = [["字體格式", "圖片格式"]]
        expected_list = [["字體格式", "數學公式格式"]]
        sample_ids = ["sample_1"]

        result = metrics_calculator.compute(detected_list, expected_list, sample_ids)

        # Verify the conversion worked correctly through the results
        assert result.total_samples == 1
        assert result.per_sample[0].confusion_matrix.true_positives == 1  # 字體格式
        assert result.per_sample[0].confusion_matrix.false_positives == 1  # 圖片格式
        assert (
            result.per_sample[0].confusion_matrix.false_negatives == 1
        )  # 數學公式格式

    def test_convert_to_multilabel_empty(
        self,
        metrics_calculator: BenchmarkMetrics,
    ) -> None:
        """Test multi-label conversion with empty inputs."""
        detected_list: list[list[str]] = [[]]
        expected_list: list[list[str]] = [[]]
        sample_ids = ["sample_1"]

        result = metrics_calculator.compute(detected_list, expected_list, sample_ids)

        assert result.per_sample[0].confusion_matrix.true_positives == 0
        assert result.per_sample[0].confusion_matrix.false_positives == 0
        assert result.per_sample[0].confusion_matrix.false_negatives == 0

    def test_convert_to_multilabel_unknown_rule(
        self,
        metrics_calculator: BenchmarkMetrics,
    ) -> None:
        """Test handling of unknown rule names."""
        detected_list = [["字體格式", "未知規則"]]
        expected_list = [["字體格式"]]
        sample_ids = ["sample_1"]

        # Should ignore unknown rules without failure
        result = metrics_calculator.compute(detected_list, expected_list, sample_ids)

        # Only 字體格式 should be counted
        assert result.per_sample[0].confusion_matrix.true_positives == 1
        assert result.per_sample[0].confusion_matrix.false_positives == 0

    def test_calculate_sample_metrics_perfect(
        self,
        metrics_calculator: BenchmarkMetrics,
    ) -> None:
        """Test metrics calculation with perfect prediction."""
        detected_list = [["字體格式", "圖片格式"]]
        expected_list = [["字體格式", "圖片格式"]]
        sample_ids = ["sample_1"]

        result = metrics_calculator.compute(detected_list, expected_list, sample_ids)
        sample_metrics = result.per_sample[0]

        assert sample_metrics.precision == 1.0
        assert sample_metrics.recall == 1.0
        assert sample_metrics.f1 == 1.0
        assert sample_metrics.jaccard == 1.0
        assert sample_metrics.hamming_loss == 0.0
        assert sample_metrics.confusion_matrix.true_positives == EXPECTED_TRUE_POSITIVES
        assert sample_metrics.confusion_matrix.false_positives == 0
        assert sample_metrics.confusion_matrix.false_negatives == 0

    def test_calculate_sample_metrics_no_detection(
        self,
        metrics_calculator: BenchmarkMetrics,
    ) -> None:
        """Test metrics when nothing is detected."""
        detected_list: list[list[str]] = [[]]
        expected_list: list[list[str]] = [["字體格式", "圖片格式"]]
        sample_ids = ["sample_1"]

        result = metrics_calculator.compute(detected_list, expected_list, sample_ids)
        sample_metrics = result.per_sample[0]

        assert sample_metrics.precision == 0.0
        assert sample_metrics.recall == 0.0
        assert sample_metrics.f1 == 0.0
        assert sample_metrics.confusion_matrix.true_positives == 0
        assert (
            sample_metrics.confusion_matrix.false_negatives == EXPECTED_FALSE_NEGATIVES
        )

    def test_calculate_sample_metrics_all_false_positives(
        self,
        metrics_calculator: BenchmarkMetrics,
    ) -> None:
        """Test metrics with only false positives."""
        detected_list: list[list[str]] = [["字體格式", "圖片格式"]]
        expected_list: list[list[str]] = [[]]
        sample_ids = ["sample_1"]

        result = metrics_calculator.compute(detected_list, expected_list, sample_ids)
        sample_metrics = result.per_sample[0]

        assert sample_metrics.precision == 0.0
        assert sample_metrics.recall == 0.0
        assert sample_metrics.f1 == 0.0
        assert (
            sample_metrics.confusion_matrix.false_positives == EXPECTED_FALSE_POSITIVES
        )
        assert sample_metrics.confusion_matrix.true_positives == 0

    def test_calculate_sample_metrics_partial(
        self,
        metrics_calculator: BenchmarkMetrics,
    ) -> None:
        """Test metrics with partial match."""
        detected_list = [["字體格式", "圖片格式"]]
        expected_list = [["字體格式", "數學公式格式"]]
        sample_ids = ["sample_1"]

        result = metrics_calculator.compute(detected_list, expected_list, sample_ids)
        sample_metrics = result.per_sample[0]

        # TP=1 (字體格式), FP=1 (圖片格式), FN=1 (數學公式格式)
        assert (
            sample_metrics.confusion_matrix.true_positives
            == EXPECTED_CONFUSION_MATRIX_ONE
        )
        assert (
            sample_metrics.confusion_matrix.false_positives
            == EXPECTED_CONFUSION_MATRIX_ONE
        )
        assert (
            sample_metrics.confusion_matrix.false_negatives
            == EXPECTED_CONFUSION_MATRIX_ONE
        )
        assert sample_metrics.precision == EXPECTED_PRECISION_HALF  # 1/(1+1)
        assert sample_metrics.recall == EXPECTED_RECALL_HALF  # 1/(1+1)
        assert (
            pytest.approx(sample_metrics.f1, EXPECTED_PRECISION_TOLERANCE)
            == EXPECTED_F1_HALF
        )

    def test_calculate_sample_metrics_jaccard(
        self,
        metrics_calculator: BenchmarkMetrics,
    ) -> None:
        """Test Jaccard similarity calculation."""
        detected_list = [["字體格式", "圖片格式"]]
        expected_list = [["字體格式", "數學公式格式"]]
        sample_ids = ["sample_1"]

        result = metrics_calculator.compute(detected_list, expected_list, sample_ids)
        sample_metrics = result.per_sample[0]

        # Intersection 包含字體格式, 數量為 1
        # Union 包含字體格式、圖片格式、數學公式格式, 數量為 3
        # Jaccard = 1/3 ≈ 0.333
        assert (
            pytest.approx(sample_metrics.jaccard, EXPECTED_PRECISION_TOLERANCE)
            == EXPECTED_JACCARD_THIRD
        )

    def test_aggregate_metrics_empty_list(
        self,
        metrics_calculator: BenchmarkMetrics,
    ) -> None:
        """Test aggregation with empty lists."""
        result = metrics_calculator.compute([], [], [])
        assert result.total_samples == 0

    def test_aggregate_metrics_single_sample(
        self,
        metrics_calculator: BenchmarkMetrics,
    ) -> None:
        """Test aggregation with single sample."""
        detected_list = [["字體格式", "圖片格式"]]
        expected_list = [["字體格式", "數學公式格式"]]
        sample_ids = ["sample_1"]

        result = metrics_calculator.compute(detected_list, expected_list, sample_ids)

        assert result.hamming_loss >= 0
        assert result.jaccard_score >= 0
        assert len(result.per_rule) > 0
        assert result.overall.precision >= 0

    def test_aggregate_metrics_multiple_samples(
        self,
        metrics_calculator: BenchmarkMetrics,
    ) -> None:
        """Test aggregation with multiple samples."""
        detected_list = [
            ["字體格式"],
            ["字體格式", "圖片格式"],
            ["圖片格式", "數學公式格式"],
        ]
        expected_list = [
            ["字體格式", "數學公式格式"],
            ["字體格式", "圖片格式"],
            ["數學公式格式"],
        ]
        sample_ids = ["sample_1", "sample_2", "sample_3"]

        result = metrics_calculator.compute(detected_list, expected_list, sample_ids)

        assert len(result.per_rule) > 0
        assert result.macro_average.precision >= 0
        assert result.micro_average.precision >= 0

        # Check overall counts
        assert result.total_confusion_matrix.true_positives > 0
        assert result.total_confusion_matrix.false_positives >= 0
        assert result.total_confusion_matrix.false_negatives >= 0
        assert 0 <= result.overall.precision <= 1
        assert 0 <= result.overall.recall <= 1
        assert 0 <= result.overall.f1 <= 1

    def test_aggregate_per_rule_metrics(
        self,
        metrics_calculator: BenchmarkMetrics,
    ) -> None:
        """Test per-rule metrics calculation."""
        # Sample 1: detected=字體格式, expected=字體格式 (TP)
        # Sample 2: detected=圖片格式, expected=圖片格式 (TP)
        detected_list = [
            ["字體格式"],
            ["圖片格式"],
        ]
        expected_list = [
            ["字體格式"],
            ["圖片格式"],
        ]
        sample_ids = ["sample_1", "sample_2"]

        result = metrics_calculator.compute(detected_list, expected_list, sample_ids)

        per_rule = result.per_rule

        # 字體格式: TP=1, FP=0, FN=0
        assert per_rule["字體格式"].confusion_matrix.true_positives == 1
        assert per_rule["字體格式"].confusion_matrix.false_positives == 0
        assert per_rule["字體格式"].confusion_matrix.false_negatives == 0
        assert per_rule["字體格式"].precision == 1.0

        # 圖片格式: TP=1, FP=0, FN=0
        assert per_rule["圖片格式"].confusion_matrix.true_positives == 1
        assert per_rule["圖片格式"].precision == 1.0

    def test_aggregate_hamming_loss(self, metrics_calculator: BenchmarkMetrics) -> None:
        """Test Hamming loss calculation."""
        # Perfect prediction
        detected_list = [["字體格式"]]
        expected_list = [["字體格式"]]
        sample_ids = ["sample_1"]

        result = metrics_calculator.compute(detected_list, expected_list, sample_ids)
        assert result.hamming_loss == 0.0

        # All wrong - with 3 rules, hamming_loss = 2/3 (1 FP + 1 FN out of 3 labels)
        detected_list = [["圖片格式"]]
        expected_list = [["字體格式"]]
        sample_ids = ["sample_1"]

        result = metrics_calculator.compute(detected_list, expected_list, sample_ids)
        assert (
            pytest.approx(result.hamming_loss, EXPECTED_PRECISION_TOLERANCE)
            == EXPECTED_HAMMING_LOSS_TWO_THIRDS
        )

    def test_zero_division_handling(self, metrics_calculator: BenchmarkMetrics) -> None:
        """Test handling of zero division scenarios."""
        # No expected errors, no detected errors
        detected_list: list[list[str]] = [[]]
        expected_list: list[list[str]] = [[]]
        sample_ids = ["sample_1"]

        result = metrics_calculator.compute(detected_list, expected_list, sample_ids)

        # Should handle gracefully without division errors
        assert result.overall.precision == 0.0
        assert result.overall.recall == 0.0
        assert result.overall.f1 == 0.0

    def test_metrics_with_all_rules(self) -> None:
        """Test metrics when all rules are used."""
        calc = BenchmarkMetrics(["Rule A", "Rule B", "Rule C"])

        detected_list = [["Rule A", "Rule B", "Rule C"]]
        expected_list = [["Rule A", "Rule B", "Rule C"]]
        sample_ids = ["sample_1"]

        result = calc.compute(detected_list, expected_list, sample_ids)

        assert result.overall.precision == 1.0
        assert result.overall.recall == 1.0
        assert result.overall.f1 == 1.0
        assert result.total_confusion_matrix.true_positives == EXPECTED_TOTAL_TP_PERFECT

    def test_metrics_consistency(self, metrics_calculator: BenchmarkMetrics) -> None:
        """Test that metrics are consistent across calls."""
        detected_list = [["字體格式", "圖片格式"]]
        expected_list = [["字體格式", "數學公式格式"]]
        sample_ids = ["sample_1"]

        result1 = metrics_calculator.compute(detected_list, expected_list, sample_ids)
        result2 = metrics_calculator.compute(detected_list, expected_list, sample_ids)

        # Should get identical results
        assert result1.overall.precision == result2.overall.precision
        assert result1.overall.recall == result2.overall.recall
        assert result1.overall.f1 == result2.overall.f1

    def test_f1_score_formula(self, metrics_calculator: BenchmarkMetrics) -> None:
        """Test F1 score calculation formula."""
        detected_list = [["字體格式"]]
        expected_list = [["字體格式", "圖片格式"]]
        sample_ids = ["sample_1"]

        result = metrics_calculator.compute(detected_list, expected_list, sample_ids)

        # TP=1, FP=0, FN=1
        # Precision = 1/(1+0) = 1.0
        # Recall = 1/(1+1) = 0.5
        # F1 = 2 * (1.0 * 0.5) / (1.0 + 0.5) = 0.667
        assert result.overall.precision == 1.0
        assert result.overall.recall == EXPECTED_RECALL_HALF
        assert (
            pytest.approx(result.overall.f1, EXPECTED_PRECISION_TOLERANCE)
            == EXPECTED_F1_TWO_THIRDS
        )

    def test_duplicate_rules_in_lists(
        self,
        metrics_calculator: BenchmarkMetrics,
    ) -> None:
        """Test handling of duplicate rules in detected/expected lists."""
        # Duplicate rules should be treated as single occurrences
        detected_list = [["字體格式", "字體格式", "圖片格式"]]
        expected_list = [["字體格式", "圖片格式", "圖片格式"]]
        sample_ids = ["sample_1"]

        result = metrics_calculator.compute(detected_list, expected_list, sample_ids)

        # Should deduplicate: detected={字體格式, 圖片格式}, expected={字體格式, 圖片格式}
        # Perfect match after deduplication
        assert (
            result.per_sample[0].confusion_matrix.true_positives
            == EXPECTED_TRUE_POSITIVES
        )
        assert result.per_sample[0].confusion_matrix.false_positives == 0
        assert result.per_sample[0].confusion_matrix.false_negatives == 0
        assert result.per_sample[0].precision == 1.0
        assert result.per_sample[0].recall == 1.0

    def test_rule_names_ordering_consistency(self) -> None:
        """Test that rule name ordering doesn't affect results."""
        # Create two calculators with different rule orders
        rules_order1 = ["Rule A", "Rule B", "Rule C"]
        rules_order2 = ["Rule C", "Rule A", "Rule B"]

        calc1 = BenchmarkMetrics(rules_order1)
        calc2 = BenchmarkMetrics(rules_order2)

        detected_list = [["Rule A", "Rule B"]]
        expected_list = [["Rule A", "Rule C"]]
        sample_ids = ["sample_1"]

        result1 = calc1.compute(detected_list, expected_list, sample_ids)
        result2 = calc2.compute(detected_list, expected_list, sample_ids)

        # Results should be identical regardless of rule order
        assert result1.overall.precision == result2.overall.precision
        assert result1.overall.recall == result2.overall.recall
        assert result1.overall.f1 == result2.overall.f1
        assert (
            result1.per_sample[0].confusion_matrix.true_positives
            == result2.per_sample[0].confusion_matrix.true_positives
        )

    def test_minimal_rules_scenarios(self) -> None:
        """Test metrics with minimal rules (need at least 2 for multilabel)."""
        # Use 2 rules to satisfy sklearn's multilabel requirement
        calc = BenchmarkMetrics(["Rule A", "Rule B"])

        # Scenario 1: True positive for one rule
        result = calc.compute([["Rule A"]], [["Rule A"]], ["sample_1"])
        assert result.overall.precision == 1.0
        assert result.overall.recall == 1.0
        assert result.per_sample[0].confusion_matrix.true_positives == 1

        # Scenario 2: False positive
        result = calc.compute(
            [["Rule A"], ["Rule B"]],
            [[], ["Rule B"]],
            ["sample_2", "sample_3"],
        )
        # First sample: FP=1, second sample: TP=1
        # Overall: precision = 1/(1+1) = 0.5
        assert result.overall.precision == EXPECTED_PRECISION_HALF
        assert (
            result.per_sample[0].confusion_matrix.false_positives
            == EXPECTED_CONFUSION_MATRIX_ONE
        )
        assert (
            result.per_sample[1].confusion_matrix.true_positives
            == EXPECTED_CONFUSION_MATRIX_ONE
        )

        # Scenario 3: False negative
        result = calc.compute(
            [[], ["Rule A"]],
            [["Rule A"], ["Rule A"]],
            ["sample_4", "sample_5"],
        )
        # First sample: FN=1, second sample: TP=1
        # Overall: recall = 1/(1+1) = 0.5
        assert result.overall.recall == EXPECTED_RECALL_HALF
        assert (
            result.per_sample[0].confusion_matrix.false_negatives
            == EXPECTED_CONFUSION_MATRIX_ONE
        )
        assert (
            result.per_sample[1].confusion_matrix.true_positives
            == EXPECTED_CONFUSION_MATRIX_ONE
        )

    def test_large_number_of_rules(self) -> None:
        """Test metrics computation with large number of rules."""
        # Create 100 rules
        rules = [f"Rule_{i:03d}" for i in range(LARGE_RULE_COUNT)]
        calc = BenchmarkMetrics(rules)

        # Detect first 50, expect last 50
        detected = [rules[:LARGE_RULE_HALF]]
        expected = [rules[LARGE_RULE_HALF:]]
        sample_ids = ["sample_1"]

        result = calc.compute(detected, expected, sample_ids)

        # All detections are FP, all expectations are FN
        assert result.per_sample[0].confusion_matrix.true_positives == 0
        assert result.per_sample[0].confusion_matrix.false_positives == LARGE_RULE_HALF
        assert result.per_sample[0].confusion_matrix.false_negatives == LARGE_RULE_HALF
        assert result.overall.precision == 0.0
        assert result.overall.recall == 0.0
