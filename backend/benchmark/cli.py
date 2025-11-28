import argparse
import asyncio
import os
import sys
from pathlib import Path
from typing import TYPE_CHECKING

from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from containers import ApplicationContainer
from utils import logger

if TYPE_CHECKING:
    from db.database import Database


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
  # Run benchmark with default dataset
  python -m benchmark.cli

  # Run benchmark with custom dataset
  python -m benchmark.cli --dataset datasets/benchmark/my_dataset.jsonl

  # Run with verbose logging
  python -m benchmark.cli --verbose
        """,
    )

    parser.add_argument(
        "--dataset",
        "-d",
        type=str,
        default="datasets/benchmark/dataset.jsonl",
        help="Path to the JSONL dataset file (default: datasets/benchmark/dataset.jsonl)",
    )

    parser.add_argument(
        "--verbose",
        "-v",
        action="store_true",
        help="Enable verbose logging",
    )

    return parser.parse_args()


async def main() -> int:
    args = parse_args()

    # Set environment to testing for benchmark execution
    os.environ["ENVIRONMENT"] = "testing"
    logger.debug("Environment set to: testing")

    # Configure logging
    if args.verbose:
        import logging  # noqa: PLC0415

        logging.getLogger().setLevel(logging.DEBUG)

    console = Console()

    # Use dataset from args, output is fixed
    dataset_path = Path(args.dataset)
    output_dir = "datasets/benchmark/results/"

    logger.debug(f"Dataset: {dataset_path}")
    logger.debug(f"Output: {output_dir}")

    try:
        # Validate dataset path
        if not dataset_path.exists():
            logger.error(f"Dataset file not found: {dataset_path}")
            return 1

        container = ApplicationContainer()
        db: Database = container.database()
        checkpoint_manager = container.checkpoint_manager()
        runner = container.benchmark_runner()

        await db.reset()
        await checkpoint_manager.setup()

        # Run benchmark
        results = await runner.run(
            dataset_path=dataset_path,
            output_dir=output_dir,
        )

        # Print summary
        console.print()
        console.print(
            Panel.fit(
                "[bold green]✓ Benchmark Evaluation Completed[/bold green]",
                border_style="green",
            ),
        )

        metrics = results.get("metrics")
        if metrics and metrics.overall:
            overall = metrics.overall

            # Create performance table
            perf_table = Table(title="Overall Performance", show_header=False)
            perf_table.add_column("Metric", style="cyan")
            perf_table.add_column("Value", style="magenta")

            perf_table.add_row("Precision", f"{overall.precision:.4f}")
            perf_table.add_row("Recall", f"{overall.recall:.4f}")
            perf_table.add_row("F1 Score", f"{overall.f1:.4f}")

            console.print(perf_table)

        # Create summary table
        summary_table = Table(title="Evaluation Summary", show_header=False)
        summary_table.add_column("Metric", style="cyan")
        summary_table.add_column("Value", style="green")

        summary_table.add_row(
            "Total Samples",
            str(metrics.total_samples if metrics else 0),
        )
        summary_table.add_row(
            "Successful",
            str(metrics.successful_evaluations if metrics else 0),
        )
        summary_table.add_row(
            "Failed",
            str(
                (metrics.total_samples - metrics.successful_evaluations)
                if metrics
                else 0,
            ),
        )

        console.print(summary_table)

        # Print report paths
        if results.get("report_paths"):
            console.print("\n[bold cyan]Reports saved:[/bold cyan]")
            for format_type, path in results["report_paths"].items():
                console.print(f"  - {format_type}: [dim]{path}[/dim]")

        # Cleanup resources
        try:
            await container.database().dispose()
        except Exception as e:
            logger.warning(f"Error during container cleanup: {e}")
    except KeyboardInterrupt:
        console.print("\n[yellow]Benchmark interrupted by user[/yellow]")
        return 130  # Standard exit code for SIGINT

    except Exception as e:
        console.print(f"\n[bold red]Benchmark failed:[/bold red] {e}")
        logger.error(f"Benchmark failed: {e}", exc_info=True)
        return 1
    else:
        return 0


def cli_main() -> None:
    """CLI entry point wrapper."""
    exit_code = asyncio.run(main())
    sys.exit(exit_code)


if __name__ == "__main__":
    cli_main()
