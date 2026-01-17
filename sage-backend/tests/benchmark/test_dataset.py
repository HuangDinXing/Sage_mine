"""Unit tests for BenchmarkDataset."""

import json
from collections.abc import Generator
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any

import pytest

from benchmark.dataset import BenchmarkDataset, BenchmarkSample, ErrorAnnotation

# Test constants
EXPECTED_SAMPLE_COUNT = 2
EXPECTED_ERROR_COUNT = 3
EXPECTED_UNIQUE_RULES = 3
EXPECTED_AVG_ERRORS = 1.5
SINGLE_ERROR_COUNT = 1


class TestBenchmarkDataset:
    """Test suite for BenchmarkDataset."""

    @pytest.fixture
    def sample_jsonl_content(self) -> list[dict[str, Any]]:
        """Create sample JSONL content for testing."""
        return [
            {
                "id": "sample_001",
                "pdf_path": "papers/thesis_001.pdf",
                "expected_errors": [
                    {"rule_name": "字體格式"},
                    {"rule_name": "圖片格式"},
                ],
                "metadata": {"title": "Test Thesis 1"},
            },
            {
                "id": "sample_002",
                "pdf_path": "papers/thesis_002.pdf",
                "expected_errors": [{"rule_name": "數學公式格式"}],
            },
        ]

    @pytest.fixture
    def temp_dataset(
        self,
        sample_jsonl_content: list[dict[str, Any]],
    ) -> Generator[Path]:
        """Create a temporary dataset file."""
        with TemporaryDirectory() as tmpdir:
            dataset_path = Path(tmpdir) / "test_dataset.jsonl"

            # Write JSONL file
            with dataset_path.open("w", encoding="utf-8") as f:
                for item in sample_jsonl_content:
                    f.write(json.dumps(item, ensure_ascii=False) + "\n")

            yield dataset_path

    def test_load_dataset_success(self, temp_dataset: Path) -> None:
        """Test successful dataset loading."""
        dataset = BenchmarkDataset(temp_dataset)

        assert len(dataset) == EXPECTED_SAMPLE_COUNT
        assert dataset.samples[0].id == "sample_001"
        assert dataset.samples[1].id == "sample_002"

    def test_load_dataset_with_empty_lines(
        self,
        sample_jsonl_content: list[dict[str, Any]],
    ) -> None:
        """Test loading dataset with empty lines."""
        with TemporaryDirectory() as tmpdir:
            dataset_path = Path(tmpdir) / "test_dataset.jsonl"

            with dataset_path.open("w", encoding="utf-8") as f:
                f.write(json.dumps(sample_jsonl_content[0], ensure_ascii=False) + "\n")
                f.write("\n")  # Empty line
                f.write(json.dumps(sample_jsonl_content[1], ensure_ascii=False) + "\n")

            dataset = BenchmarkDataset(dataset_path)
            assert len(dataset) == EXPECTED_SAMPLE_COUNT

    def test_load_dataset_invalid_json(self) -> None:
        """Test loading dataset with invalid JSON."""
        with TemporaryDirectory() as tmpdir:
            dataset_path = Path(tmpdir) / "invalid.jsonl"

            with dataset_path.open("w", encoding="utf-8") as f:
                f.write('{"id": "sample_001", "invalid json\n')

            # Should skip invalid line and raise ValueError if no valid samples
            with pytest.raises(ValueError, match="No valid samples found"):
                BenchmarkDataset(dataset_path)

    def test_load_dataset_file_not_found(self) -> None:
        """Test loading non-existent dataset file."""
        with pytest.raises(FileNotFoundError):
            BenchmarkDataset("/nonexistent/path/dataset.jsonl")

    def test_dataset_iteration(self, temp_dataset: Path) -> None:
        """Test iterating over dataset samples."""
        dataset = BenchmarkDataset(temp_dataset)
        samples = list(dataset)

        assert len(samples) == EXPECTED_SAMPLE_COUNT
        assert all(isinstance(s, BenchmarkSample) for s in samples)

    def test_dataset_indexing(self, temp_dataset: Path) -> None:
        """Test accessing samples by index."""
        dataset = BenchmarkDataset(temp_dataset)

        assert dataset[0].id == "sample_001"
        assert dataset[1].id == "sample_002"

    def test_get_all_rule_names(self, temp_dataset: Path) -> None:
        """Test extracting all unique rule names."""
        dataset = BenchmarkDataset(temp_dataset)
        rule_names = dataset.get_all_rule_names()

        assert rule_names == {"字體格式", "圖片格式", "數學公式格式"}

    def test_get_samples_by_rule(self, temp_dataset: Path) -> None:
        """Test filtering samples by rule name."""
        dataset = BenchmarkDataset(temp_dataset)

        samples = dataset.get_samples_by_rule("字體格式")
        assert len(samples) == 1
        assert samples[0].id == "sample_001"

        samples = dataset.get_samples_by_rule("數學公式格式")
        assert len(samples) == 1
        assert samples[0].id == "sample_002"

    def test_get_statistics(self, temp_dataset: Path) -> None:
        """Test dataset statistics calculation."""
        dataset = BenchmarkDataset(temp_dataset)
        stats = dataset.calculate_statistics()

        assert stats["total_samples"] == EXPECTED_SAMPLE_COUNT
        assert stats["total_expected_errors"] == EXPECTED_ERROR_COUNT
        assert stats["avg_errors_per_sample"] == EXPECTED_AVG_ERRORS
        assert stats["unique_rules"] == EXPECTED_UNIQUE_RULES
        assert stats["rule_distribution"]["字體格式"] == SINGLE_ERROR_COUNT
        assert stats["rule_distribution"]["圖片格式"] == SINGLE_ERROR_COUNT
        assert stats["rule_distribution"]["數學公式格式"] == SINGLE_ERROR_COUNT

    def test_validate_rule_names_success(self, temp_dataset: Path) -> None:
        """Test successful rule name validation."""
        dataset = BenchmarkDataset(temp_dataset)
        valid_rules = {"字體格式", "圖片格式", "數學公式格式", "其他規則"}

        # Should not raise exception
        dataset.validate_rule_names(valid_rules)

    def test_validate_rule_names_failure(self, temp_dataset: Path) -> None:
        """Test rule name validation with invalid rules."""
        dataset = BenchmarkDataset(temp_dataset)
        valid_rules = {"字體格式", "圖片格式"}  # Missing 數學公式格式

        with pytest.raises(ValueError, match="Invalid rule names found"):
            dataset.validate_rule_names(valid_rules)

    def test_validate_rule_names_detailed_error(self, temp_dataset: Path) -> None:
        """Test detailed error message in validation."""
        dataset = BenchmarkDataset(temp_dataset)
        valid_rules = {"字體格式"}

        try:
            dataset.validate_rule_names(valid_rules)
            pytest.fail("Should have raised ValueError")
        except ValueError as e:
            error_msg = str(e)
            assert "圖片格式" in error_msg
            assert "數學公式格式" in error_msg
            assert "sample_001" in error_msg
            assert "sample_002" in error_msg

    def test_benchmark_sample_validation(self) -> None:
        """Test BenchmarkSample field validation."""
        # Valid sample
        sample = BenchmarkSample(
            id="test_001",
            pdf_path="papers/test.pdf",
            expected_errors=[ErrorAnnotation(rule_name="字體格式")],
        )
        assert sample.id == "test_001"

        # Invalid PDF extension
        with pytest.raises(ValueError, match="File must be a PDF"):
            BenchmarkSample(
                id="test_002",
                pdf_path="papers/test.txt",
                expected_errors=[],
            )

    def test_benchmark_sample_pdf_extension_case_insensitive(self) -> None:
        """Test that PDF extension validation is case-insensitive."""
        # Test various case combinations
        valid_extensions = ["test.pdf", "test.PDF", "test.Pdf", "test.pDf"]

        for pdf_path in valid_extensions:
            sample = BenchmarkSample(
                id="test_001",
                pdf_path=pdf_path,
                expected_errors=[],
            )
            assert sample.pdf_path == pdf_path

    def test_benchmark_sample_empty_expected_errors(self) -> None:
        """Test sample with no expected errors."""
        sample = BenchmarkSample(
            id="test_001",
            pdf_path="test.pdf",
            expected_errors=[],
        )
        assert len(sample.expected_errors) == 0
        assert sample.metadata == {}

    def test_benchmark_sample_with_metadata(self) -> None:
        """Test sample with additional metadata."""
        metadata = {
            "title": "Test Thesis",
            "author": "Test Author",
            "year": 2024,
        }
        sample = BenchmarkSample(
            id="test_001",
            pdf_path="test.pdf",
            expected_errors=[],
            metadata=metadata,
        )
        assert sample.metadata == metadata
        assert sample.metadata["title"] == "Test Thesis"

    def test_get_absolute_pdf_path_success(self) -> None:
        """Test resolving absolute PDF path."""
        with TemporaryDirectory() as tmpdir:
            dataset_root = Path(tmpdir)
            pdf_dir = dataset_root / "papers"
            pdf_dir.mkdir()

            # Create actual PDF file
            pdf_path = pdf_dir / "thesis_001.pdf"
            pdf_path.write_bytes(b"PDF content")

            dataset_path = dataset_root / "dataset.jsonl"
            dataset_path.write_text(
                json.dumps(
                    {
                        "id": "sample_001",
                        "pdf_path": "papers/thesis_001.pdf",
                        "expected_errors": [],
                    },
                ),
            )

            dataset = BenchmarkDataset(dataset_path)
            sample = dataset[0]

            absolute_path = dataset.get_absolute_pdf_path(sample)
            assert absolute_path.exists()
            assert absolute_path.name == "thesis_001.pdf"

    def test_get_absolute_pdf_path_not_found(self, temp_dataset: Path) -> None:
        """Test error when PDF file doesn't exist."""
        dataset = BenchmarkDataset(temp_dataset)
        sample = dataset[0]

        with pytest.raises(FileNotFoundError, match="PDF file not found"):
            dataset.get_absolute_pdf_path(sample)

    def test_dataset_custom_root(self) -> None:
        """Test dataset with custom root directory."""
        with TemporaryDirectory() as tmpdir:
            dataset_dir = Path(tmpdir) / "datasets"
            dataset_dir.mkdir()
            data_root = Path(tmpdir) / "data"
            data_root.mkdir()

            dataset_path = dataset_dir / "dataset.jsonl"
            dataset_path.write_text(
                json.dumps(
                    {
                        "id": "sample_001",
                        "pdf_path": "test.pdf",
                        "expected_errors": [],
                    },
                ),
            )

            dataset = BenchmarkDataset(dataset_path, dataset_root=data_root)
            assert dataset.dataset_root == data_root

    def test_empty_dataset(self) -> None:
        """Test handling of empty dataset file."""
        with TemporaryDirectory() as tmpdir:
            dataset_path = Path(tmpdir) / "empty.jsonl"
            dataset_path.write_text("")

            with pytest.raises(ValueError, match="No valid samples found"):
                BenchmarkDataset(dataset_path)

    def test_load_dataset_mixed_valid_invalid(
        self,
        sample_jsonl_content: list[dict[str, Any]],
    ) -> None:
        """Test loading dataset with both valid and invalid samples."""
        with TemporaryDirectory() as tmpdir:
            dataset_path = Path(tmpdir) / "mixed.jsonl"

            with dataset_path.open("w", encoding="utf-8") as f:
                # Valid sample
                f.write(json.dumps(sample_jsonl_content[0], ensure_ascii=False) + "\n")
                # Invalid JSON line
                f.write('{"id": "invalid", broken json\n')
                # Invalid schema (missing required fields)
                f.write(json.dumps({"id": "sample_003"}) + "\n")
                # Another valid sample
                f.write(json.dumps(sample_jsonl_content[1], ensure_ascii=False) + "\n")

            dataset = BenchmarkDataset(dataset_path)

            # Should load only the 2 valid samples
            assert len(dataset) == EXPECTED_SAMPLE_COUNT
            assert dataset.samples[0].id == "sample_001"
            assert dataset.samples[1].id == "sample_002"

    def test_load_dataset_all_samples_invalid(self) -> None:
        """Test loading dataset where all samples are invalid."""
        with TemporaryDirectory() as tmpdir:
            dataset_path = Path(tmpdir) / "all_invalid.jsonl"

            with dataset_path.open("w", encoding="utf-8") as f:
                # Invalid JSON
                f.write('{"id": "test", invalid\n')
                # Invalid schema
                f.write(json.dumps({"id": "test2"}) + "\n")
                # Invalid PDF extension
                f.write(
                    json.dumps(
                        {
                            "id": "test3",
                            "pdf_path": "test.txt",
                            "expected_errors": [],
                        },
                    )
                    + "\n",
                )

            with pytest.raises(ValueError, match="No valid samples found"):
                BenchmarkDataset(dataset_path)
