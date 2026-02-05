import argparse
import asyncio
import logging
import os
import sys
from pathlib import Path
from typing import TYPE_CHECKING, Any

from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from containers import ApplicationContainer
from utils.logging_config import get_logger, setup_logging

logger = get_logger(__name__)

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


def _setup_environment(args: argparse.Namespace) -> None:
    """Set up environment and configure logging.

    Args:
        args: Parsed command-line arguments
    """
    os.environ["ENVIRONMENT"] = "testing"
    logger.debug("benchmark_environment_set", environment="testing")

    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)

    setup_logging()


async def _initialize_dependencies() -> tuple[Any, ...]:
    """Initialize application dependencies with proper DI setup.

    Returns:
        Tuple of (container, database, checkpoint_manager, runner)
    """
    # Create and wire container for CLI context
    container = ApplicationContainer()

    # Wire the packages needed for benchmark execution
    container.wire(
        packages=["benchmark", "agents", "services", "utils"],
    )

    # Now extract dependencies (wiring enables @inject to work)
    db: Database = container.database()
    checkpoint_manager = container.checkpoint_manager()
    runner = container.benchmark_runner()

    await db.reset()
    await checkpoint_manager.setup()

    return container, db, checkpoint_manager, runner


def _create_performance_table(overall: Any) -> Table:
    """Create performance metrics table.

    Args:
        overall: Overall performance metrics

    Returns:
        Rich Table with performance metrics
    """
    perf_table = Table(title="Overall Performance", show_header=False)
    perf_table.add_column("Metric", style="cyan")
    perf_table.add_column("Value", style="magenta")

    perf_table.add_row("Precision", f"{overall.precision:.4f}")
    perf_table.add_row("Recall", f"{overall.recall:.4f}")
    perf_table.add_row("F1 Score", f"{overall.f1:.4f}")

    return perf_table


def _create_summary_table(metrics: Any) -> Table:
    """Create evaluation summary table.

    Args:
        metrics: Evaluation metrics

    Returns:
        Rich Table with evaluation summary
    """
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
            (metrics.total_samples - metrics.successful_evaluations) if metrics else 0,
        ),
    )

    return summary_table


def _display_results(console: Console, results: dict[str, Any]) -> None:
    """Display benchmark results.

    Args:
        console: Rich Console instance
        results: Benchmark results dictionary
    """
    console.print()
    console.print(
        Panel.fit(
            "[bold green]✓ Benchmark Evaluation Completed[/bold green]",
            border_style="green",
        ),
    )

    metrics = results.get("metrics")
    if metrics and metrics.overall:
        perf_table = _create_performance_table(metrics.overall)
        console.print(perf_table)

    summary_table = _create_summary_table(metrics)
    console.print(summary_table)

    if results.get("report_paths"):
        console.print("\n[bold cyan]Reports saved:[/bold cyan]")
        for format_type, path in results["report_paths"].items():
            console.print(f"  - {format_type}: [dim]{path}[/dim]")


async def main() -> int:
    args = parse_args()
    _setup_environment(args)

    console = Console()
    dataset_path = Path(args.dataset)
    output_dir = "datasets/benchmark/results/"

    logger.debug(
        "benchmark_cli_config", dataset=str(dataset_path), output_dir=output_dir,
    )

    try:
        if not dataset_path.exists():
            logger.error("benchmark_dataset_not_found", dataset_path=str(dataset_path))
            return 1

        container, _db, _checkpoint_manager, runner = await _initialize_dependencies()

        results = await runner.run(
            dataset_path=dataset_path,
            output_dir=output_dir,
        )

        _display_results(console, results)

        try:
            await container.database().dispose()
        except Exception as e:
            logger.warning("benchmark_container_cleanup_error", error=str(e))
    except KeyboardInterrupt:
        console.print("\n[yellow]Benchmark interrupted by user[/yellow]")
        return 130
    except Exception as e:
        console.print(f"\n[bold red]Benchmark failed:[/bold red] {e}")
        logger.exception("benchmark_execution_failed", error=str(e))
        return 1
    else:
        return 0


def cli_main() -> None:
    """CLI entry point wrapper."""
    exit_code = asyncio.run(main())
    sys.exit(exit_code)


if __name__ == "__main__":
    cli_main()
