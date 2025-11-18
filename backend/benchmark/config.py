"""Configuration options for benchmark system."""

import os
from dataclasses import dataclass


@dataclass
class BenchmarkConfig:
    """Configuration for benchmark evaluation.

    Attributes:
        max_concurrent: Maximum number of concurrent evaluations
        cleanup_enabled: Whether to cleanup benchmark data after completion
        sample_timeout: Timeout in seconds for each sample evaluation (0 = no timeout)
        progress_bar_enabled: Whether to display progress bar using tqdm
    """

    max_concurrent: int = 1
    cleanup_enabled: bool = True
    sample_timeout: int = 0
    progress_bar_enabled: bool = True

    @classmethod
    def from_env(cls) -> "BenchmarkConfig":
        """Load configuration from environment variables.

        Environment variables:
            BENCHMARK_MAX_CONCURRENT: Maximum concurrent evaluations (default: 5)
            BENCHMARK_CLEANUP: Enable cleanup (default: true)
            BENCHMARK_TIMEOUT: Sample timeout in seconds (default: 0, no timeout)
            BENCHMARK_PROGRESS_BAR: Enable progress bar (default: true)

        Returns:
            BenchmarkConfig instance
        """
        return cls(
            max_concurrent=int(os.getenv("BENCHMARK_MAX_CONCURRENT", "5")),
            cleanup_enabled=os.getenv("BENCHMARK_CLEANUP", "true").lower()
            in ("true", "1", "yes"),
            sample_timeout=int(os.getenv("BENCHMARK_TIMEOUT", "0")),
            progress_bar_enabled=os.getenv("BENCHMARK_PROGRESS_BAR", "true").lower()
            in ("true", "1", "yes"),
        )

    def __str__(self) -> str:
        """Return string representation of config."""
        return (
            f"BenchmarkConfig("
            f"max_concurrent={self.max_concurrent}, "
            f"cleanup_enabled={self.cleanup_enabled}, "
            f"sample_timeout={self.sample_timeout}, "
            f"progress_bar_enabled={self.progress_bar_enabled})"
        )
