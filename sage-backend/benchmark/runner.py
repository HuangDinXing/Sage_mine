import shutil
import time
from pathlib import Path
from typing import Any
from uuid import UUID

from rich.console import Console
from rich.progress import (
    BarColumn,
    Progress,
    SpinnerColumn,
    TextColumn,
    TimeElapsedColumn,
)
from rich.table import Table

from benchmark.dataset import BenchmarkDataset
from benchmark.evaluator import BenchmarkEvaluator, EvaluationResult
from benchmark.metrics import BenchmarkMetrics, BenchmarkResults
from benchmark.reporter import BenchmarkReporter
from db.database import Database
from models.user import UserCreateData
from repositories.user_repository import UserRepository
from utils import Config, logger
from utils.thesis_vector import ThesisVector

BENCHMARK_USER_ID = UUID("00000000-0000-0000-0000-000000000001")
BENCHMARK_USER_EMAIL = "benchmark@system.internal"
BENCHMARK_USERNAME = "benchmark_system"
BENCHMARK_USER_PASSWORD = "benchmark_system_no_login"  # noqa: S105


class BenchmarkRunner:
    def __init__(
        self,
        evaluator: BenchmarkEvaluator,
        database: Database,
        config: Config,
    ):
        self.__evaluator = evaluator
        self.__database = database
        self.__config = config

    async def run(
        self,
        dataset_path: str | Path,
        output_dir: str | Path | None = None,
    ) -> dict[str, Any]:
        try:
            await self.__ensure_user_exists()

            dataset = BenchmarkDataset(dataset_path)
            dataset_statistics = dataset.calculate_statistics()
            self.__print_dataset_stats(dataset_statistics)

            output_dir = self.__ensure_output_directory_exists(dataset_path, output_dir)

            evaluation_results = await self.__evaluate_all_samples(dataset=dataset)

            computed_metrics = self.__compute_metrics(dataset, evaluation_results)

            reporter = BenchmarkReporter(output_dir)
            report_paths = reporter.generate_report(
                dataset=dataset,
                evaluation_results=evaluation_results,
                metrics=computed_metrics,
            )

            return {
                "dataset_stats": dataset_statistics,
                "evaluation_results": [
                    result.to_dict() for result in evaluation_results
                ],
                "metrics": computed_metrics,
                "report_paths": report_paths,
            }
        finally:
            # Create system ThesisVector instance for cleanup
            thesis_vector = ThesisVector(config=self.__config)
            thesis_vector.reset()
            await self.__cleanup_benchmark_images()

    def __ensure_output_directory_exists(
        self,
        dataset_path: str | Path,
        output_dir: str | Path | None = None,
    ) -> Path:
        if output_dir is None:
            output_dir = Path(dataset_path).parent / "results"

        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)

        return output_dir

    async def __cleanup_benchmark_images(self) -> None:
        benchmark_image_dir = Path("/app/files/images/benchmark")
        if benchmark_image_dir.exists():
            try:
                shutil.rmtree(benchmark_image_dir)
                logger.info("Cleaned up benchmark images directory")
            except Exception as e:
                logger.warning("Failed to clean benchmark images: %s", e)

        # Recreate the directory
        benchmark_image_dir.mkdir(parents=True, exist_ok=True)

    async def __ensure_user_exists(self) -> None:
        async with self.__database.get_session() as db_session:
            user_repo = UserRepository(db_session)

            existing_user = await user_repo.get_user_by_id(BENCHMARK_USER_ID)

            if existing_user:
                return

            await user_repo.create_user(
                UserCreateData(
                    email=BENCHMARK_USER_EMAIL,
                    username=BENCHMARK_USERNAME,
                    hashed_password=BENCHMARK_USER_PASSWORD,
                ),
            )

    async def __evaluate_all_samples(
        self,
        dataset: BenchmarkDataset,
    ) -> list[EvaluationResult]:
        evaluation_results: list[EvaluationResult] = []
        overall_start_time = time.time()

        progress_bar = self.__create_progress_bar()

        with progress_bar:
            task_id = progress_bar.add_task(
                "[cyan]Evaluating samples...",
                total=len(dataset),
            )

            for sample_index, sample in enumerate(dataset, start=1):
                progress_bar.update(
                    task_id,
                    description=f"[cyan]Evaluating {sample.id}...",
                )

                sample_start_time = time.time()

                try:
                    result = await self.__evaluator.evaluate_sample(
                        sample,
                        str(dataset.dataset_root),
                    )

                    sample_elapsed_time = time.time() - sample_start_time
                except Exception as e:
                    sample_elapsed_time = time.time() - sample_start_time
                    logger.error(
                        "sample_evaluation_failed",
                        extra={
                            "sample_index": sample_index,
                            "total_samples": len(dataset),
                            "sample_id": sample.id,
                            "elapsed_time": sample_elapsed_time,
                            "error": str(e),
                        },
                        exc_info=True,
                    )
                    result = EvaluationResult(
                        sample_id=sample.id,
                        pdf_path=sample.pdf_path,
                        detected_rules=[],
                        expected_rules=[
                            error.rule_name for error in sample.expected_errors
                        ],
                        success=False,
                        error=str(e),
                    )

                evaluation_results.append(result)
                progress_bar.update(task_id, advance=1)

        total_elapsed_time = time.time() - overall_start_time
        average_time_per_sample = (
            total_elapsed_time / len(dataset) if len(dataset) > 0 else 0
        )

        logger.info(
            "[green]Completed %d evaluations in %.1fs (avg: %.1fs/sample)\r\n",
            len(dataset),
            total_elapsed_time,
            average_time_per_sample,
        )

        return evaluation_results

    def __compute_metrics(
        self,
        dataset: BenchmarkDataset,
        evaluation_results: list[EvaluationResult],
    ) -> BenchmarkResults:
        # Collect all rule names from dataset and results
        all_rule_names = dataset.get_all_rule_names()
        for result in evaluation_results:
            if result.success:
                all_rule_names.update(result.detected_rules)

        sorted_rule_names = sorted(all_rule_names)

        # Prepare data for metrics computation
        detected_rules_list = []
        expected_rules_list = []
        sample_ids = []

        for result in evaluation_results:
            if result.success:
                detected_rules_list.append(result.detected_rules)
                expected_rules_list.append(result.expected_rules)
                sample_ids.append(result.sample_id)

        metrics_calculator = BenchmarkMetrics(sorted_rule_names)
        return metrics_calculator.compute(
            detected_rules_list,
            expected_rules_list,
            sample_ids,
        )

    def __print_dataset_stats(self, stats: dict[str, Any]) -> None:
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

        Console().print(table)

    def __create_progress_bar(self) -> Progress:
        return Progress(
            SpinnerColumn(),
            TextColumn("{task.description}"),
            BarColumn(),
            TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
            TextColumn("[cyan]{task.completed}/{task.total}"),
            TimeElapsedColumn(),
            console=Console(),
            transient=True,
            refresh_per_second=5,
        )
