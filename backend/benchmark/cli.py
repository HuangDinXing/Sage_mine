"""Command-line interface for running benchmark evaluations.

Provides a convenient CLI tool for executing benchmarks on the MistakesAnalyzer.
"""

import argparse
import asyncio
import os
import sys
from pathlib import Path

from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from benchmark.evaluator import BenchmarkEvaluator
from benchmark.runner import BenchmarkRunner
from containers import ApplicationContainer
from utils import logger


def parse_args() -> argparse.Namespace:
    """Parse command-line arguments.

    Returns:
        Parsed arguments
    """
    parser = argparse.ArgumentParser(
        description="Run benchmark evaluation on MistakesAnalyzer",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Run benchmark on a dataset
  python -m benchmark.cli --dataset datasets/benchmark/example.jsonl

  # Specify output directory
  python -m benchmark.cli --dataset datasets/benchmark/example.jsonl --output results/
        """,
    )

    parser.add_argument(
        "--dataset",
        "-d",
        type=str,
        required=True,
        help="Path to the JSONL dataset file",
    )

    parser.add_argument(
        "--output",
        "-o",
        type=str,
        default=None,
        help="Output directory for reports (default: dataset_dir/results/)",
    )

    parser.add_argument(
        "--verbose",
        "-v",
        action="store_true",
        help="Enable verbose logging",
    )

    parser.add_argument(
        "--max-concurrent",
        type=int,
        default=None,
        help="Maximum number of concurrent evaluations (default: from env or 5)",
    )

    parser.add_argument(
        "--no-cleanup",
        action="store_true",
        help="Disable cleanup of benchmark data after completion",
    )

    parser.add_argument(
        "--no-progress-bar",
        action="store_true",
        help="Disable progress bar display",
    )

    return parser.parse_args()


async def main() -> int:
    """Main entry point for the CLI.

    Returns:
        Exit code (0 for success, 1 for failure)
    """
    args = parse_args()

    # Set environment to testing for benchmark execution
    os.environ["ENVIRONMENT"] = "testing"
    logger.debug("Environment set to: testing")

    # Configure logging
    if args.verbose:
        import logging  # noqa: PLC0415

        logging.getLogger().setLevel(logging.DEBUG)

    console = Console()
    logger.debug(f"Dataset: {args.dataset}")
    logger.debug(f"Output: {args.output or 'default'}")

    try:
        # Validate dataset path
        dataset_path = Path(args.dataset)
        if not dataset_path.exists():
            logger.error(f"Dataset file not found: {dataset_path}")
            return 1

        # Initialize container
        container = ApplicationContainer()

        # Get services
        mistakes_analyzer = container.mistakes_analyzer()
        thesis_service = container.thesis_service()
        upload_thesis_service = container.upload_thesis_service()
        thesis_vector = container.thesis_vector()

        # Create evaluator with all dependencies
        evaluator = BenchmarkEvaluator(
            mistakes_analyzer=mistakes_analyzer,
            thesis_service=thesis_service,
            upload_thesis_service=upload_thesis_service,
        )

        # Create benchmark configuration
        from benchmark.config import BenchmarkConfig  # noqa: PLC0415

        config = BenchmarkConfig.from_env()

        # Override with CLI arguments if provided
        if args.max_concurrent is not None:
            config.max_concurrent = args.max_concurrent
        if args.no_cleanup:
            config.cleanup_enabled = False
        if args.no_progress_bar:
            config.progress_bar_enabled = False

        # Create runner
        runner = BenchmarkRunner(
            evaluator=evaluator,
            thesis_service=thesis_service,
            upload_thesis_service=upload_thesis_service,
            thesis_vector=thesis_vector,
            config=config,
        )

        # Run benchmark
        results = await runner.run(
            dataset_path=dataset_path,
            output_dir=args.output,
        )

        # Print summary
        console.print()
        console.print(
            Panel.fit(
                "[bold green]✓ Benchmark Evaluation Completed[/bold green]",
                border_style="green",
            ),
        )

        metrics = results.get("metrics", {})
        if metrics.get("aggregated", {}).get("overall"):
            overall = metrics["aggregated"]["overall"]

            # Create performance table
            perf_table = Table(title="Overall Performance", show_header=False)
            perf_table.add_column("Metric", style="cyan")
            perf_table.add_column("Value", style="magenta")

            perf_table.add_row("Precision", f"{overall['precision']:.4f}")
            perf_table.add_row("Recall", f"{overall['recall']:.4f}")
            perf_table.add_row("F1 Score", f"{overall['f1']:.4f}")

            console.print(perf_table)

        # Create summary table
        summary_table = Table(title="Evaluation Summary", show_header=False)
        summary_table.add_column("Metric", style="cyan")
        summary_table.add_column("Value", style="green")

        summary_table.add_row("Total Samples", str(metrics.get("total_samples", 0)))
        summary_table.add_row(
            "Successful",
            str(metrics.get("successful_evaluations", 0)),
        )
        summary_table.add_row(
            "Failed",
            str(metrics.get("failed_evaluations", 0)),
        )

        console.print(summary_table)

        # Print report paths
        if results.get("report_paths"):
            console.print("\n[bold cyan]Reports saved:[/bold cyan]")
            for format_type, path in results["report_paths"].items():
                console.print(f"  - {format_type}: [dim]{path}[/dim]")

        return 0

    except KeyboardInterrupt:
        console.print("\n[yellow]Benchmark interrupted by user[/yellow]")
        return 130  # Standard exit code for SIGINT

    except Exception as e:
        console.print(f"\n[bold red]Benchmark failed:[/bold red] {e}")
        logger.error(f"Benchmark failed: {e}", exc_info=True)
        return 1


def cli_main() -> None:
    """CLI entry point wrapper."""
    exit_code = asyncio.run(main())
    sys.exit(exit_code)


if __name__ == "__main__":
    cli_main()
