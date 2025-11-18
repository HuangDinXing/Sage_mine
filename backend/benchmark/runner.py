"""Benchmark runner orchestrating the entire evaluation process.

Coordinates dataset loading, sample evaluation, metrics calculation,
and result reporting.
"""

import asyncio
import time
from pathlib import Path
from typing import Any
from uuid import UUID

from rich.console import Console
from rich.panel import Panel
from rich.status import Status
from rich.table import Table

from benchmark.config import BenchmarkConfig
from benchmark.dataset import BenchmarkDataset, BenchmarkSample
from benchmark.evaluator import BenchmarkEvaluator
from benchmark.metrics import BenchmarkMetrics
from benchmark.reporter import BenchmarkReporter
from db_config import AsyncSessionFactory
from repositories.thesis_repository import ThesisRepository
from repositories.user_repository import UserRepository
from services.thesis_service import ThesisService
from services.upload_thesis_service import UploadThesisService
from utils import ThesisVector, logger

# Fixed benchmark user UUID
BENCHMARK_USER_ID = UUID("00000000-0000-0000-0000-000000000001")
BENCHMARK_USER_EMAIL = "benchmark@system.internal"
BENCHMARK_USERNAME = "benchmark_system"


class BenchmarkRunner:
    """Main runner for benchmark evaluation.

    Orchestrates the entire benchmark process from loading datasets
    to generating final reports.
    """

    def __init__(
        self,
        evaluator: BenchmarkEvaluator,
        thesis_service: ThesisService,
        upload_thesis_service: UploadThesisService,
        thesis_vector: ThesisVector,
        config: BenchmarkConfig | None = None,
    ):
        """Initialize the benchmark runner.

        Args:
            evaluator: BenchmarkEvaluator instance (dependencies already injected)
            thesis_service: Service for thesis operations
            upload_thesis_service: Service for uploading thesis PDFs
            thesis_vector: ThesisVector instance for cleanup
            config: Benchmark configuration (uses env vars if None)
        """
        self.evaluator = evaluator
        self.thesis_service = thesis_service
        self.upload_thesis_service = upload_thesis_service
        self.thesis_vector = thesis_vector
        self.config = config or BenchmarkConfig.from_env()
        self.console = Console()
        self._status_active = False
        self.status = None  # Will be initialized in run()

    async def run(
        self,
        dataset_path: str | Path,
        output_dir: str | Path | None = None,
    ) -> dict[str, Any]:
        """Run the complete benchmark evaluation.

        Args:
            dataset_path: Path to the JSONL dataset file
            output_dir: Directory to save output reports. If None, uses dataset directory.

        Returns:
            Dictionary containing all benchmark results and metrics
        """
        self.console.print()
        self.console.print(
            Panel.fit(
                "[bold cyan]Starting Benchmark Evaluation[/bold cyan]",
                border_style="cyan",
            ),
        )

        # Create a status for showing current stage
        self.status = Status("", console=self.console, spinner="dots")

        self.status.update("[cyan]Initializing...")
        self.status.start()
        self._status_active = True

        logger.debug(f"Dataset: {dataset_path}")

        # Ensure benchmark user exists
        await self._ensure_benchmark_user()

        # Track created thesis IDs for cleanup
        created_thesis_ids: list[UUID] = []

        try:
            # Load dataset
            self.status.update("[cyan]Loading dataset...")
            dataset = BenchmarkDataset(dataset_path)
            self.status.update(f"[green]✓ Loaded {len(dataset)} samples")
            await asyncio.sleep(0.8)  # Brief pause to show status

            # Validate rule names against system rules
            from agents.mistakes_analysis.rule_parser import parse_rules

            system_rules = parse_rules()
            valid_rule_names = {rule.name for rule in system_rules}
            logger.debug(f"Validating against {len(valid_rule_names)} system rules")

            try:
                dataset.validate_rule_names(valid_rule_names)
            except ValueError as e:
                logger.error("Dataset validation failed")
                raise

            # Print dataset statistics
            stats = dataset.get_statistics()
            self.status.stop()
            self._status_active = False
            self._print_dataset_stats(stats)
            self.status.start()
            self._status_active = True

            # Prepare output directory
            if output_dir is None:
                output_dir = Path(dataset_path).parent / "results"
            output_dir = Path(output_dir)
            output_dir.mkdir(parents=True, exist_ok=True)

            # Log configuration
            logger.debug(f"Benchmark configuration: {self.config}")

            # Evaluate all samples with concurrency control
            self.status.update(
                f"[cyan]Starting evaluation of {len(dataset)} samples..."
            )
            evaluation_results = await self._evaluate_samples_parallel(
                dataset=dataset,
                created_thesis_ids=created_thesis_ids,
            )

            # Calculate metrics
            if not self._status_active:
                self.status.start()
                self._status_active = True
            self.status.update("[cyan]Calculating metrics...")
            metrics = self._calculate_metrics(dataset, evaluation_results)

            # Generate report
            self.status.update("[cyan]Generating reports...")
            reporter = BenchmarkReporter(output_dir)
            report_paths = reporter.generate_report(
                dataset=dataset,
                evaluation_results=evaluation_results,
                metrics=metrics,
            )

            self.status.update("[green]✓ All tasks completed")
            await asyncio.sleep(0.8)  # Brief pause to show final status
            self.status.stop()
            self._status_active = False
            logger.debug(f"Reports saved to: {output_dir}")

            return {
                "dataset_stats": stats,
                "evaluation_results": evaluation_results,
                "metrics": metrics,
                "report_paths": report_paths,
            }
        finally:
            # Clean up all benchmark data (if enabled)
            if self.config.cleanup_enabled:
                if not self._status_active:
                    self.status.start()
                    self._status_active = True
                self.status.update("[cyan]Cleaning up benchmark data...")
                await self._cleanup_benchmark_data(created_thesis_ids)
                self.status.update("[green]Cleanup completed")
                await asyncio.sleep(0.5)
                self.status.stop()
                self._status_active = False
            else:
                if self._status_active:
                    self.status.stop()
                    self._status_active = False
                logger.debug("Cleanup disabled, benchmark data will remain in database")

    async def _evaluate_samples_parallel(
        self,
        dataset: BenchmarkDataset,
        created_thesis_ids: list[UUID],
    ) -> list[dict[str, Any]]:
        """Evaluate samples in parallel with concurrency control.

        Args:
            dataset: The benchmark dataset
            created_thesis_ids: List to track created thesis IDs

        Returns:
            List of evaluation results
        """

        semaphore = asyncio.Semaphore(self.config.max_concurrent)
        evaluation_results = []

        async def _process_sample_with_logging(
            idx: int,
            sample: BenchmarkSample,
        ) -> dict[str, Any]:
            """Process a single sample with timing and progress logging."""
            async with semaphore:
                start_time = time.time()
                logger.debug(f"[{idx}/{len(dataset)}] Starting evaluation: {sample.id}")

                try:
                    result = await self.evaluator.evaluate_sample(
                        sample,
                        str(dataset.dataset_root),
                    )

                    elapsed = time.time() - start_time
                    status = "✓" if result.get("success") else "✗"
                    logger.debug(
                        f"[{idx}/{len(dataset)}] {status} Completed {sample.id} "
                        f"in {elapsed:.2f}s",
                    )

                    # Track thesis ID for cleanup
                    if result.get("thesis_id"):
                        created_thesis_ids.append(UUID(result["thesis_id"]))

                    return result

                except Exception as e:
                    elapsed = time.time() - start_time
                    logger.error(
                        f"[{idx}/{len(dataset)}] ✗ Failed {sample.id} "
                        f"in {elapsed:.2f}s: {e}",
                        exc_info=True,
                    )
                    return {
                        "sample_id": sample.id,
                        "pdf_path": sample.pdf_path,
                        "detected_rules": [],
                        "expected_rules": [
                            error.rule_name for error in sample.expected_errors
                        ],
                        "success": False,
                        "error": str(e),
                    }

        # Stop status to allow progress bar to display properly
        self.status.stop()
        self._status_active = False
        logger.debug(
            f"Starting parallel evaluation (max {self.config.max_concurrent} concurrent tasks)",
        )
        overall_start = time.time()

        # Create tasks for all samples
        tasks = [
            _process_sample_with_logging(idx, sample)
            for idx, sample in enumerate(dataset, start=1)
        ]

        # Execute all tasks with optional progress bar
        if self.config.progress_bar_enabled:
            try:
                from rich.progress import (
                    BarColumn,
                    Progress,
                    SpinnerColumn,
                    TaskID,
                    TextColumn,
                    TimeElapsedColumn,
                )  # noqa: PLC0415

                evaluation_results = []

                # Create custom progress bar with status display
                progress = Progress(
                    SpinnerColumn(),
                    TextColumn("{task.description}"),
                    BarColumn(),
                    TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
                    TextColumn("[cyan]{task.completed}/{task.total}"),
                    TimeElapsedColumn(),
                    console=self.console,
                )

                with progress:
                    task_id: TaskID = progress.add_task(
                        "[cyan]Evaluating samples...",
                        total=len(tasks),
                    )

                    # Process tasks and update progress
                    for coro in asyncio.as_completed(tasks):
                        result = await coro
                        evaluation_results.append(result)

                        # Update progress bar description with current status
                        status = (
                            "[green]OK[/green]"
                            if result.get("success")
                            else "[red]FAIL[/red]"
                        )
                        progress.update(
                            task_id,
                            advance=1,
                            description=f"[cyan]Evaluating samples... {status} {result['sample_id']}",
                        )

            except ImportError:
                logger.warning(
                    "rich.progress not available, falling back to no progress bar",
                )
                evaluation_results = await asyncio.gather(*tasks)
        else:
            evaluation_results = await asyncio.gather(*tasks)

        overall_elapsed = time.time() - overall_start
        avg_time = overall_elapsed / len(dataset) if len(dataset) > 0 else 0

        # Restart status and show completion
        self.status.start()
        self._status_active = True
        self.status.update(
            f"[green]Completed {len(dataset)} evaluations in {overall_elapsed:.1f}s "
            f"(avg: {avg_time:.1f}s/sample)",
        )
        await asyncio.sleep(0.5)  # Brief pause to show completion

        return evaluation_results

    def _calculate_metrics(
        self,
        dataset: BenchmarkDataset,
        evaluation_results: list[dict[str, Any]],
    ) -> dict[str, Any]:
        """Calculate benchmark metrics from evaluation results.

        Args:
            dataset: The benchmark dataset
            evaluation_results: List of evaluation results

        Returns:
            Dictionary containing calculated metrics
        """
        # Get all rule names from dataset (expected rules)
        rule_names_set = dataset.get_all_rule_names()

        # Collect all detected rule names from evaluation results
        for result in evaluation_results:
            if result.get("success", False):
                detected_rules = result.get("detected_rules", [])
                rule_names_set.update(detected_rules)

        # Convert to sorted list for consistent ordering
        rule_names = sorted(rule_names_set)

        # Initialize metrics calculator
        metrics_calc = BenchmarkMetrics(rule_names)

        # Convert results to multi-label format
        y_true_list = []
        y_pred_list = []
        sample_metrics = []

        for result in evaluation_results:
            if not result.get("success", False):
                continue

            detected_rules = result["detected_rules"]
            expected_rules = result["expected_rules"]

            # Convert to multi-label
            y_pred, y_true = metrics_calc.convert_to_multilabel(
                detected_rules,
                expected_rules,
            )
            y_pred_list.append(y_pred)
            y_true_list.append(y_true)

            # Calculate per-sample metrics
            sample_metric = metrics_calc.calculate_sample_metrics(
                detected_rules,
                expected_rules,
            )
            sample_metric["sample_id"] = result["sample_id"]
            sample_metrics.append(sample_metric)

        # Aggregate metrics
        if y_true_list and y_pred_list:
            aggregated = metrics_calc.aggregate_metrics(y_true_list, y_pred_list)
        else:
            aggregated = {}

        return {
            "aggregated": aggregated,
            "per_sample": sample_metrics,
            "rule_names": rule_names,
            "total_samples": len(dataset),
            "successful_evaluations": len(
                [r for r in evaluation_results if r.get("success")],
            ),
            "failed_evaluations": len(
                [r for r in evaluation_results if not r.get("success")],
            ),
        }

    async def _ensure_benchmark_user(self) -> None:
        """Ensure benchmark user exists in the database."""
        async with AsyncSessionFactory() as db_session:
            user_repo = UserRepository(db_session)

            # Check if benchmark user exists
            existing_user = await user_repo.get_user_by_id(BENCHMARK_USER_ID)

            if not existing_user:
                logger.debug("Creating benchmark user")
                await user_repo.create_user(
                    {
                        "id": BENCHMARK_USER_ID,
                        "email": BENCHMARK_USER_EMAIL,
                        "username": BENCHMARK_USERNAME,
                        "hashed_password": "benchmark_system_no_login",
                    },
                )
                await db_session.commit()
                logger.debug(f"Benchmark user created: {BENCHMARK_USER_ID}")
            else:
                logger.debug(f"Benchmark user already exists: {BENCHMARK_USER_ID}")

    async def _cleanup_vector_store(self, thesis_ids: list[UUID]) -> None:
        """Clean up vector store for benchmark theses.

        Args:
            thesis_ids: List of thesis IDs to delete from vector store
        """
        try:
            if not thesis_ids:
                logger.debug("No thesis IDs to clean up from vector store")
                return

            logger.debug(f"Cleaning up {len(thesis_ids)} theses from vector store")

            # Delete each thesis from vector store using ThesisVector's method
            for thesis_id in thesis_ids:
                try:
                    await self.thesis_vector.delete_thesis(thesis_id)
                    logger.debug(f"Deleted thesis {thesis_id} from vector store")
                except Exception as e:
                    logger.error(
                        f"Failed to delete thesis {thesis_id} from vector store: {e}",
                    )

            logger.debug("Vector store cleanup completed")

        except Exception as e:
            logger.error(f"Failed to cleanup vector store: {e}", exc_info=True)

    async def _cleanup_benchmark_data(self, thesis_ids: list[UUID]) -> None:
        """Clean up all benchmark data from database and vector store.

        Args:
            thesis_ids: List of thesis IDs to delete
        """
        logger.debug("Cleaning up benchmark data")

        try:
            # Clean up vector store
            await self._cleanup_vector_store(thesis_ids)

            # Clean up database theses
            if thesis_ids:
                logger.debug(f"Cleaning up {len(thesis_ids)} theses from database")
                async with AsyncSessionFactory() as db_session:
                    thesis_repo = ThesisRepository(db_session)

                    for thesis_id in thesis_ids:
                        try:
                            # Delete thesis and all related data (cascade)
                            deleted = await thesis_repo.delete(thesis_id)
                            if deleted:
                                logger.debug(f"Deleted thesis: {thesis_id}")
                        except Exception as e:
                            logger.error(f"Failed to delete thesis {thesis_id}: {e}")

                    await db_session.commit()
                    logger.debug("Database cleanup completed")

            # Clean up benchmark user
            logger.debug("Cleaning up benchmark user")
            async with AsyncSessionFactory() as db_session:
                user_repo = UserRepository(db_session)

                # Check if user still has any theses (shouldn't happen)
                from sqlalchemy import select

                from models.db import Thesis

                result = await db_session.execute(
                    select(Thesis).where(Thesis.user_id == BENCHMARK_USER_ID),
                )
                remaining_theses = result.scalars().all()

                if remaining_theses:
                    logger.warning(
                        f"Benchmark user still has {len(remaining_theses)} theses, "
                        "skipping user deletion",
                    )
                else:
                    # Delete benchmark user
                    user = await user_repo.get_user_by_id(BENCHMARK_USER_ID)
                    if user:
                        await db_session.delete(user)
                        await db_session.commit()
                        logger.debug("Benchmark user deleted")

            logger.debug("Benchmark data cleaned up successfully")

        except Exception as e:
            logger.error(f"Failed to cleanup benchmark data: {e}", exc_info=True)

    def _print_dataset_stats(self, stats: dict[str, Any]) -> None:
        """Print dataset statistics in a clean table format.

        Args:
            stats: Dataset statistics dictionary
        """
        table = Table(title="Dataset Statistics", show_header=False)
        table.add_column("Metric", style="cyan")
        table.add_column("Value", style="green")

        table.add_row("Total Samples", str(stats["total_samples"]))
        table.add_row("Expected Errors", str(stats["total_expected_errors"]))
        table.add_row(
            "Avg Errors/Sample",
            f"{stats['avg_errors_per_sample']:.1f}",
        )
        table.add_row("Unique Rules", str(stats["unique_rules"]))

        self.console.print(table)
        logger.debug(f"Full statistics: {stats}")
