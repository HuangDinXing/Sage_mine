import json
from datetime import UTC, datetime
from pathlib import Path

from benchmark.dataset import BenchmarkDataset
from benchmark.evaluator import EvaluationResult
from benchmark.metrics import BenchmarkResults
from utils.logging_config import get_logger

logger = get_logger(__name__)


class BenchmarkReporter:
    def __init__(self, output_dir: str | Path):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def generate_report(
        self,
        dataset: BenchmarkDataset,
        evaluation_results: list[EvaluationResult],
        metrics: BenchmarkResults,
    ) -> dict[str, Path]:
        timestamp = datetime.now(UTC).strftime("%Y%m%d_%H%M%S")

        report_paths = {}

        # Generate JSON report
        json_path = self.output_dir / f"benchmark_report_{timestamp}.json"
        self.__generate_json_report(
            json_path,
            dataset,
            evaluation_results,
            metrics,
        )
        report_paths["json"] = json_path

        # Generate Markdown report
        md_path = self.output_dir / f"benchmark_report_{timestamp}.md"
        self.__generate_markdown_report(
            md_path,
            dataset,
            evaluation_results,
            metrics,
        )
        report_paths["markdown"] = md_path

        logger.debug(
            "benchmark_reports_generated",
            output_directory=str(self.output_dir),
            report_count=len(report_paths),
        )
        return report_paths

    def __generate_json_report(
        self,
        output_path: Path,
        dataset: BenchmarkDataset,
        evaluation_results: list[EvaluationResult],
        metrics: BenchmarkResults,
    ) -> None:
        report = {
            "metadata": {
                "timestamp": datetime.now(UTC).isoformat(),
                "dataset_path": str(dataset.dataset_path),
                "total_samples": len(dataset),
            },
            "dataset_statistics": dataset.calculate_statistics(),
            "evaluation_results": [result.to_dict() for result in evaluation_results],
            "metrics": metrics.to_dict(),
        }

        with output_path.open("w", encoding="utf-8") as f:
            json.dump(report, f, indent=2, ensure_ascii=False)

        logger.debug(
            "benchmark_json_report_saved",
            output_path=str(output_path),
        )

    def _generate_header(self, dataset: BenchmarkDataset) -> str:
        """Generate report header section.

        Args:
            dataset: Benchmark dataset

        Returns:
            Formatted header string
        """
        timestamp = datetime.now(UTC).strftime("%Y-%m-%d %H:%M:%S")
        return f"""# Benchmark Evaluation Report

**Generated at:** {timestamp}
**Dataset:** {dataset.dataset_path}
"""

    def _generate_dataset_stats(self, dataset: BenchmarkDataset) -> str:
        """Generate dataset statistics section.

        Args:
            dataset: Benchmark dataset

        Returns:
            Formatted dataset statistics string
        """
        stats = dataset.calculate_statistics()
        return f"""## Dataset Statistics

- **Total Samples:** {stats["total_samples"]}
- **Total Expected Errors:** {stats["total_expected_errors"]}
- **Average Errors per Sample:** {stats["avg_errors_per_sample"]:.2f}
- **Unique Rules:** {stats["unique_rules"]}
"""

    def _generate_overall_performance(self, metrics: BenchmarkResults) -> str:
        """Generate overall performance section with all average metrics.

        Args:
            metrics: Benchmark results metrics

        Returns:
            Formatted overall performance string
        """
        return f"""## Overall Performance

### Summary Metrics

- **Precision:** {metrics.overall.precision:.4f}
- **Recall:** {metrics.overall.recall:.4f}
- **F1 Score:** {metrics.overall.f1:.4f}
- **True Positives:** {metrics.total_confusion_matrix.true_positives}
- **False Positives:** {metrics.total_confusion_matrix.false_positives}
- **False Negatives:** {metrics.total_confusion_matrix.false_negatives}

### Macro Average (unweighted mean per rule)

- **Precision:** {metrics.macro_average.precision:.4f}
- **Recall:** {metrics.macro_average.recall:.4f}
- **F1 Score:** {metrics.macro_average.f1:.4f}

### Micro Average (aggregate all classes)

- **Precision:** {metrics.micro_average.precision:.4f}
- **Recall:** {metrics.micro_average.recall:.4f}
- **F1 Score:** {metrics.micro_average.f1:.4f}

### Weighted Average (by support)

- **Precision:** {metrics.weighted_average.precision:.4f}
- **Recall:** {metrics.weighted_average.recall:.4f}
- **F1 Score:** {metrics.weighted_average.f1:.4f}

### Additional Metrics

- **Hamming Loss:** {metrics.hamming_loss:.4f}
- **Jaccard Score:** {metrics.jaccard_score:.4f}
"""

    def _generate_per_rule_table(self, metrics: BenchmarkResults) -> str:
        """Generate per-rule performance table.

        Args:
            metrics: Benchmark results metrics

        Returns:
            Formatted per-rule table string
        """
        lines = ["## Per-Rule Performance", ""]

        if metrics.per_rule:
            lines.append(
                "| Rule Name | Precision | Recall | F1 Score | Support | TP | FP | FN |",
            )
            lines.append(
                "|-----------|-----------|--------|----------|---------|----|----|-----|",
            )

            for rule_name, rule_metrics in sorted(metrics.per_rule.items()):
                lines.append(
                    f"| {rule_name} | "
                    f"{rule_metrics.precision:.4f} | "
                    f"{rule_metrics.recall:.4f} | "
                    f"{rule_metrics.f1:.4f} | "
                    f"{rule_metrics.support} | "
                    f"{rule_metrics.confusion_matrix.true_positives} | "
                    f"{rule_metrics.confusion_matrix.false_positives} | "
                    f"{rule_metrics.confusion_matrix.false_negatives} |",
                )

            lines.append("")

        return "\n".join(lines)

    def _generate_per_sample_table(self, metrics: BenchmarkResults) -> str:
        """Generate per-sample results table.

        Args:
            metrics: Benchmark results metrics

        Returns:
            Formatted per-sample table string
        """
        lines = ["## Per-Sample Results", ""]

        if metrics.per_sample:
            lines.append("| Sample ID | Precision | Recall | F1 Score | TP | FP | FN |")
            lines.append(
                "|-----------|-----------|--------|----------|----|----|-----|",
            )

            lines.extend(
                f"| {sample_metric.sample_id} | "
                f"{sample_metric.precision:.4f} | "
                f"{sample_metric.recall:.4f} | "
                f"{sample_metric.f1:.4f} | "
                f"{sample_metric.confusion_matrix.true_positives} | "
                f"{sample_metric.confusion_matrix.false_positives} | "
                f"{sample_metric.confusion_matrix.false_negatives} |"
                for sample_metric in metrics.per_sample
            )

            lines.append("")

        return "\n".join(lines)

    def _generate_evaluation_summary(
        self,
        metrics: BenchmarkResults,
        evaluation_results: list[EvaluationResult],
    ) -> str:
        """Generate evaluation summary section.

        Args:
            metrics: Benchmark results metrics
            evaluation_results: List of evaluation results

        Returns:
            Formatted evaluation summary string
        """
        failed = [r for r in evaluation_results if not r.success]

        summary = f"""## Evaluation Summary

- **Total Samples:** {metrics.total_samples}
- **Successful Evaluations:** {metrics.successful_evaluations}
- **Failed Evaluations:** {metrics.total_samples - metrics.successful_evaluations}
"""

        if failed:
            summary += "\n### Failed Samples\n\n"
            summary += "\n".join(
                f"- **{result.sample_id}**: {result.error or 'Unknown error'}"
                for result in failed
            )
            summary += "\n"

        return summary

    def __generate_markdown_report(
        self,
        output_path: Path,
        dataset: BenchmarkDataset,
        evaluation_results: list[EvaluationResult],
        metrics: BenchmarkResults,
    ) -> None:
        sections = [
            self._generate_header(dataset),
            self._generate_dataset_stats(dataset),
            self._generate_overall_performance(metrics),
            self._generate_per_rule_table(metrics),
            self._generate_per_sample_table(metrics),
            self._generate_evaluation_summary(metrics, evaluation_results),
        ]

        report_content = "\n".join(sections)

        with output_path.open("w", encoding="utf-8") as f:
            f.write(report_content)

        logger.debug(
            "benchmark_markdown_report_saved",
            output_path=str(output_path),
        )
