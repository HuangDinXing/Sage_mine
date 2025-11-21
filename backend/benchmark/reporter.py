import json
from datetime import datetime
from pathlib import Path

from benchmark.dataset import BenchmarkDataset
from benchmark.evaluator import EvaluationResult
from benchmark.metrics import BenchmarkResults
from utils import logger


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
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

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
            "reports_generated",
            extra={
                "output_directory": str(self.output_dir),
                "report_count": len(report_paths),
            },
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
                "timestamp": datetime.now().isoformat(),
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
            "json_report_saved",
            extra={"output_path": str(output_path)},
        )

    def __generate_markdown_report(
        self,
        output_path: Path,
        dataset: BenchmarkDataset,
        evaluation_results: list[EvaluationResult],
        metrics: BenchmarkResults,
    ) -> None:
        lines = []

        # Header
        lines.append("# Benchmark Evaluation Report")
        lines.append("")
        lines.append(
            f"**Generated at:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        )
        lines.append(f"**Dataset:** {dataset.dataset_path}")
        lines.append("")

        # Dataset Statistics
        lines.append("## Dataset Statistics")
        lines.append("")
        stats = dataset.calculate_statistics()
        lines.append(f"- **Total Samples:** {stats['total_samples']}")
        lines.append(f"- **Total Expected Errors:** {stats['total_expected_errors']}")
        lines.append(
            f"- **Average Errors per Sample:** {stats['avg_errors_per_sample']:.2f}",
        )
        lines.append(f"- **Unique Rules:** {stats['unique_rules']}")
        lines.append("")

        # Overall Metrics
        lines.append("## Overall Performance")
        lines.append("")

        # Overall metrics
        lines.append("### Summary Metrics")
        lines.append("")
        lines.append(f"- **Precision:** {metrics.overall.precision:.4f}")
        lines.append(f"- **Recall:** {metrics.overall.recall:.4f}")
        lines.append(f"- **F1 Score:** {metrics.overall.f1:.4f}")
        lines.append(
            f"- **True Positives:** {metrics.total_confusion_matrix.true_positives}",
        )
        lines.append(
            f"- **False Positives:** {metrics.total_confusion_matrix.false_positives}",
        )
        lines.append(
            f"- **False Negatives:** {metrics.total_confusion_matrix.false_negatives}",
        )
        lines.append("")

        # Macro/Micro/Weighted averages
        lines.append("### Macro Average (unweighted mean per rule)")
        lines.append("")
        lines.append(f"- **Precision:** {metrics.macro_average.precision:.4f}")
        lines.append(f"- **Recall:** {metrics.macro_average.recall:.4f}")
        lines.append(f"- **F1 Score:** {metrics.macro_average.f1:.4f}")
        lines.append("")

        lines.append("### Micro Average (aggregate all classes)")
        lines.append("")
        lines.append(f"- **Precision:** {metrics.micro_average.precision:.4f}")
        lines.append(f"- **Recall:** {metrics.micro_average.recall:.4f}")
        lines.append(f"- **F1 Score:** {metrics.micro_average.f1:.4f}")
        lines.append("")

        lines.append("### Weighted Average (by support)")
        lines.append("")
        lines.append(f"- **Precision:** {metrics.weighted_average.precision:.4f}")
        lines.append(f"- **Recall:** {metrics.weighted_average.recall:.4f}")
        lines.append(f"- **F1 Score:** {metrics.weighted_average.f1:.4f}")
        lines.append("")

        # Additional metrics
        lines.append("### Additional Metrics")
        lines.append("")
        lines.append(f"- **Hamming Loss:** {metrics.hamming_loss:.4f}")
        lines.append(f"- **Jaccard Score:** {metrics.jaccard_score:.4f}")
        lines.append("")

        # Per-rule metrics
        lines.append("## Per-Rule Performance")
        lines.append("")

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

        # Per-sample results
        lines.append("## Per-Sample Results")
        lines.append("")

        if metrics.per_sample:
            lines.append("| Sample ID | Precision | Recall | F1 Score | TP | FP | FN |")
            lines.append(
                "|-----------|-----------|--------|----------|----|----|-----|",
            )

            for sample_metric in metrics.per_sample:
                lines.append(
                    f"| {sample_metric.sample_id} | "
                    f"{sample_metric.precision:.4f} | "
                    f"{sample_metric.recall:.4f} | "
                    f"{sample_metric.f1:.4f} | "
                    f"{sample_metric.confusion_matrix.true_positives} | "
                    f"{sample_metric.confusion_matrix.false_positives} | "
                    f"{sample_metric.confusion_matrix.false_negatives} |",
                )

            lines.append("")

        # Evaluation summary
        lines.append("## Evaluation Summary")
        lines.append("")
        lines.append(f"- **Total Samples:** {metrics.total_samples}")
        lines.append(
            f"- **Successful Evaluations:** {metrics.successful_evaluations}",
        )
        lines.append(
            f"- **Failed Evaluations:** {metrics.total_samples - metrics.successful_evaluations}",
        )
        lines.append("")

        # Failed samples (if any)
        failed = [r for r in evaluation_results if not r.success]
        if failed:
            lines.append("### Failed Samples")
            lines.append("")
            for result in failed:
                lines.append(
                    f"- **{result.sample_id}**: {result.error or 'Unknown error'}",
                )
            lines.append("")

        # Write to file
        with output_path.open("w", encoding="utf-8") as f:
            f.write("\n".join(lines))

        logger.debug(
            "markdown_report_saved",
            extra={"output_path": str(output_path)},
        )
