"""Report generation for benchmark results.

Creates comprehensive reports in multiple formats (JSON, HTML, Markdown)
with visualizations and detailed metrics.
"""

import json
from datetime import datetime
from pathlib import Path
from typing import Any

from benchmark.dataset import BenchmarkDataset
from utils import logger


class BenchmarkReporter:
    """Generate reports from benchmark evaluation results.

    Supports multiple output formats including JSON, HTML, and Markdown.
    """

    def __init__(self, output_dir: str | Path):
        """Initialize the reporter.

        Args:
            output_dir: Directory to save report files
        """
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def generate_report(
        self,
        dataset: BenchmarkDataset,
        evaluation_results: list[dict[str, Any]],
        metrics: dict[str, Any],
    ) -> dict[str, Path]:
        """Generate all report formats.

        Args:
            dataset: The benchmark dataset
            evaluation_results: List of evaluation results
            metrics: Calculated metrics

        Returns:
            Dictionary mapping report format to file path
        """
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")  # noqa: DTZ005

        report_paths = {}

        # Generate JSON report
        json_path = self.output_dir / f"benchmark_report_{timestamp}.json"
        self._generate_json_report(
            json_path,
            dataset,
            evaluation_results,
            metrics,
        )
        report_paths["json"] = json_path

        # Generate Markdown report
        md_path = self.output_dir / f"benchmark_report_{timestamp}.md"
        self._generate_markdown_report(
            md_path,
            dataset,
            evaluation_results,
            metrics,
        )
        report_paths["markdown"] = md_path

        logger.debug(f"Generated reports in {self.output_dir}")
        return report_paths

    def _generate_json_report(
        self,
        output_path: Path,
        dataset: BenchmarkDataset,
        evaluation_results: list[dict[str, Any]],
        metrics: dict[str, Any],
    ) -> None:
        """Generate JSON format report.

        Args:
            output_path: Path to save JSON file
            dataset: The benchmark dataset
            evaluation_results: List of evaluation results
            metrics: Calculated metrics
        """
        report = {
            "metadata": {
                "timestamp": datetime.now().isoformat(),  # noqa: DTZ005
                "dataset_path": str(dataset.dataset_path),
                "total_samples": len(dataset),
            },
            "dataset_statistics": dataset.get_statistics(),
            "evaluation_results": evaluation_results,
            "metrics": metrics,
        }

        with output_path.open("w", encoding="utf-8") as f:
            json.dump(report, f, indent=2, ensure_ascii=False)

        logger.debug(f"JSON report saved to {output_path}")

    def _generate_markdown_report(
        self,
        output_path: Path,
        dataset: BenchmarkDataset,
        evaluation_results: list[dict[str, Any]],
        metrics: dict[str, Any],
    ) -> None:
        """Generate Markdown format report.

        Args:
            output_path: Path to save Markdown file
            dataset: The benchmark dataset
            evaluation_results: List of evaluation results
            metrics: Calculated metrics
        """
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
        stats = dataset.get_statistics()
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

        if metrics.get("aggregated"):
            agg = metrics["aggregated"]

            # Overall metrics
            if "overall" in agg:
                overall = agg["overall"]
                lines.append("### Summary Metrics")
                lines.append("")
                lines.append(f"- **Precision:** {overall['precision']:.4f}")
                lines.append(f"- **Recall:** {overall['recall']:.4f}")
                lines.append(f"- **F1 Score:** {overall['f1']:.4f}")
                lines.append(f"- **True Positives:** {overall['true_positives']}")
                lines.append(f"- **False Positives:** {overall['false_positives']}")
                lines.append(f"- **False Negatives:** {overall['false_negatives']}")
                lines.append("")

            # Macro/Micro averages
            if "macro_avg" in agg:
                macro = agg["macro_avg"]
                lines.append("### Macro Average (unweighted mean per rule)")
                lines.append("")
                lines.append(f"- **Precision:** {macro.get('precision', 0):.4f}")
                lines.append(f"- **Recall:** {macro.get('recall', 0):.4f}")
                lines.append(f"- **F1 Score:** {macro.get('f1-score', 0):.4f}")
                lines.append("")

            if "micro_avg" in agg:
                micro = agg["micro_avg"]
                lines.append("### Micro Average (aggregate all classes)")
                lines.append("")
                lines.append(f"- **Precision:** {micro.get('precision', 0):.4f}")
                lines.append(f"- **Recall:** {micro.get('recall', 0):.4f}")
                lines.append(f"- **F1 Score:** {micro.get('f1-score', 0):.4f}")
                lines.append("")

            # Additional metrics
            lines.append("### Additional Metrics")
            lines.append("")
            lines.append(f"- **Hamming Loss:** {agg.get('hamming_loss', 0):.4f}")
            lines.append(f"- **Jaccard Score:** {agg.get('jaccard_score', 0):.4f}")
            lines.append("")

        # Per-rule metrics
        lines.append("## Per-Rule Performance")
        lines.append("")

        if metrics.get("aggregated", {}).get("per_rule_metrics"):
            per_rule = metrics["aggregated"]["per_rule_metrics"]

            lines.append(
                "| Rule Name | Precision | Recall | F1 Score | Support | TP | FP | FN |",
            )
            lines.append(
                "|-----------|-----------|--------|----------|---------|----|----|-----|",
            )

            for rule_name, rule_metrics in sorted(per_rule.items()):
                lines.append(
                    f"| {rule_name} | "
                    f"{rule_metrics['precision']:.4f} | "
                    f"{rule_metrics['recall']:.4f} | "
                    f"{rule_metrics['f1']:.4f} | "
                    f"{rule_metrics['support']} | "
                    f"{rule_metrics['true_positives']} | "
                    f"{rule_metrics['false_positives']} | "
                    f"{rule_metrics['false_negatives']} |",
                )

            lines.append("")

        # Per-sample results
        lines.append("## Per-Sample Results")
        lines.append("")

        if metrics.get("per_sample"):
            lines.append("| Sample ID | Precision | Recall | F1 Score | TP | FP | FN |")
            lines.append(
                "|-----------|-----------|--------|----------|----|----|-----|",
            )

            for sample_metric in metrics["per_sample"]:
                lines.append(
                    f"| {sample_metric['sample_id']} | "
                    f"{sample_metric['precision']:.4f} | "
                    f"{sample_metric['recall']:.4f} | "
                    f"{sample_metric['f1']:.4f} | "
                    f"{sample_metric['true_positives']} | "
                    f"{sample_metric['false_positives']} | "
                    f"{sample_metric['false_negatives']} |",
                )

            lines.append("")

        # Evaluation summary
        lines.append("## Evaluation Summary")
        lines.append("")
        lines.append(f"- **Total Samples:** {metrics.get('total_samples', 0)}")
        lines.append(
            f"- **Successful Evaluations:** {metrics.get('successful_evaluations', 0)}",
        )
        lines.append(
            f"- **Failed Evaluations:** {metrics.get('failed_evaluations', 0)}",
        )
        lines.append("")

        # Failed samples (if any)
        failed = [r for r in evaluation_results if not r.get("success")]
        if failed:
            lines.append("### Failed Samples")
            lines.append("")
            for result in failed:
                lines.append(
                    f"- **{result['sample_id']}**: {result.get('error', 'Unknown error')}",
                )
            lines.append("")

        # Write to file
        with output_path.open("w", encoding="utf-8") as f:
            f.write("\n".join(lines))

        logger.debug(f"Markdown report saved to {output_path}")
