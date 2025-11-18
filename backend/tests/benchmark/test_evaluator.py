"""Unit tests for BenchmarkEvaluator."""

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import UUID

import pytest

from benchmark.dataset import BenchmarkSample, ErrorAnnotation
from benchmark.evaluator import BENCHMARK_USER_ID, BenchmarkEvaluator


class TestBenchmarkEvaluator:
    """Test suite for BenchmarkEvaluator."""

    @pytest.fixture
    def mock_mistakes_analyzer(self):
        """Create a mock MistakesAnalyzer."""
        analyzer = AsyncMock()
        analyzer.ainvoke = AsyncMock(return_value=[])
        return analyzer

    @pytest.fixture
    def mock_thesis_service(self):
        """Create a mock ThesisService."""
        return MagicMock()

    @pytest.fixture
    def mock_upload_service(self):
        """Create a mock UploadThesisService."""
        service = MagicMock()

        # Mock create_initial_thesis
        mock_thesis = MagicMock()
        mock_thesis.id = UUID("12345678-1234-1234-1234-123456789abc")
        service.create_initial_thesis = AsyncMock(return_value=mock_thesis)

        # Mock process_thesis_extraction
        service.process_thesis_extraction = AsyncMock(return_value=None)

        return service

    @pytest.fixture
    def evaluator(
        self, mock_mistakes_analyzer, mock_thesis_service, mock_upload_service
    ):
        """Create a BenchmarkEvaluator with mocked dependencies."""
        return BenchmarkEvaluator(
            mistakes_analyzer=mock_mistakes_analyzer,
            thesis_service=mock_thesis_service,
            upload_thesis_service=mock_upload_service,
        )

    @pytest.fixture
    def sample_pdf(self):
        """Create a temporary PDF file for testing."""
        with TemporaryDirectory() as tmpdir:
            pdf_path = Path(tmpdir) / "test.pdf"
            pdf_path.write_bytes(b"%PDF-1.4 test content")
            yield pdf_path

    @pytest.fixture
    def benchmark_sample(self):
        """Create a sample BenchmarkSample."""
        return BenchmarkSample(
            id="test_001",
            pdf_path="test.pdf",
            expected_errors=[
                ErrorAnnotation(rule_name="字體格式"),
                ErrorAnnotation(rule_name="圖片格式"),
            ],
        )

    @pytest.mark.asyncio
    async def test_evaluate_sample_success(
        self,
        evaluator,
        benchmark_sample,
        sample_pdf,
        mock_mistakes_analyzer,
        mock_upload_service,
    ):
        """Test successful sample evaluation."""
        # Setup mock return values
        from agents.mistakes_analysis.state import ThesisMistake

        mock_mistakes = [
            ThesisMistake(
                rule_type="字體格式",
                location="第一章",
                explanation="字體不一致",
                suggestion="統一使用相同字體",
                original_content=None,
                modified_content=None,
            ),
        ]
        mock_mistakes_analyzer.ainvoke.return_value = mock_mistakes

        # Mock database session
        with patch("db_config.AsyncSessionFactory") as mock_session:
            mock_db = AsyncMock()
            mock_session.return_value.__aenter__.return_value = mock_db
            mock_db.commit = AsyncMock()

            result = await evaluator.evaluate_sample(
                sample=benchmark_sample,
                dataset_root=str(sample_pdf.parent),
            )

        # Assertions
        assert result["success"] is True
        assert result["sample_id"] == "test_001"
        assert len(result["detected_rules"]) == 1
        assert result["detected_rules"][0] == "字體格式"
        assert len(result["expected_rules"]) == 2
        assert "thesis_id" in result
        assert result["error"] is None

        # Verify service calls
        mock_upload_service.create_initial_thesis.assert_called_once()
        mock_upload_service.process_thesis_extraction.assert_called_once()
        mock_mistakes_analyzer.ainvoke.assert_called_once()

    @pytest.mark.asyncio
    async def test_evaluate_sample_pdf_not_found(self, evaluator, benchmark_sample):
        """Test evaluation when PDF file doesn't exist."""
        result = await evaluator.evaluate_sample(
            sample=benchmark_sample,
            dataset_root="/nonexistent/path",
        )

        assert result["success"] is False
        assert result["sample_id"] == "test_001"
        assert "PDF file not found" in result["error"]
        assert len(result["detected_rules"]) == 0

    @pytest.mark.asyncio
    async def test_evaluate_sample_upload_failure(
        self,
        evaluator,
        benchmark_sample,
        sample_pdf,
        mock_upload_service,
    ):
        """Test evaluation when thesis upload fails."""
        # Mock upload service to raise exception
        mock_upload_service.create_initial_thesis.side_effect = Exception(
            "Database error"
        )

        with patch("db_config.AsyncSessionFactory") as mock_session:
            mock_db = AsyncMock()
            mock_session.return_value.__aenter__.return_value = mock_db

            result = await evaluator.evaluate_sample(
                sample=benchmark_sample,
                dataset_root=str(sample_pdf.parent),
            )

        assert result["success"] is False
        assert "Database error" in result["error"]

    @pytest.mark.asyncio
    async def test_evaluate_sample_analyzer_failure(
        self,
        evaluator,
        benchmark_sample,
        sample_pdf,
        mock_mistakes_analyzer,
    ):
        """Test evaluation when mistakes analyzer fails."""
        # Mock analyzer to raise exception
        mock_mistakes_analyzer.ainvoke.side_effect = Exception("Analysis failed")

        with patch("db_config.AsyncSessionFactory") as mock_session:
            mock_db = AsyncMock()
            mock_session.return_value.__aenter__.return_value = mock_db
            mock_db.commit = AsyncMock()

            result = await evaluator.evaluate_sample(
                sample=benchmark_sample,
                dataset_root=str(sample_pdf.parent),
            )

        assert result["success"] is False
        assert "Analysis failed" in result["error"]

    @pytest.mark.asyncio
    async def test_evaluate_sample_no_mistakes_found(
        self,
        evaluator,
        benchmark_sample,
        sample_pdf,
        mock_mistakes_analyzer,
    ):
        """Test evaluation when no mistakes are detected."""
        mock_mistakes_analyzer.ainvoke.return_value = []

        with patch("db_config.AsyncSessionFactory") as mock_session:
            mock_db = AsyncMock()
            mock_session.return_value.__aenter__.return_value = mock_db
            mock_db.commit = AsyncMock()

            result = await evaluator.evaluate_sample(
                sample=benchmark_sample,
                dataset_root=str(sample_pdf.parent),
            )

        assert result["success"] is True
        assert len(result["detected_rules"]) == 0
        assert len(result["expected_rules"]) == 2

    @pytest.mark.asyncio
    async def test_evaluate_sample_benchmark_user_id(
        self,
        evaluator,
        benchmark_sample,
        sample_pdf,
        mock_upload_service,
    ):
        """Test that benchmark user ID is used correctly."""
        with patch("db_config.AsyncSessionFactory") as mock_session:
            mock_db = AsyncMock()
            mock_session.return_value.__aenter__.return_value = mock_db
            mock_db.commit = AsyncMock()

            await evaluator.evaluate_sample(
                sample=benchmark_sample,
                dataset_root=str(sample_pdf.parent),
            )

        # Verify BENCHMARK_USER_ID was used
        call_args = mock_upload_service.create_initial_thesis.call_args
        assert call_args.kwargs["user_id"] == BENCHMARK_USER_ID

        call_args = mock_upload_service.process_thesis_extraction.call_args
        assert call_args.kwargs["user_id"] == BENCHMARK_USER_ID

    @pytest.mark.asyncio
    async def test_evaluate_sample_detected_mistakes_format(
        self,
        evaluator,
        benchmark_sample,
        sample_pdf,
        mock_mistakes_analyzer,
    ):
        """Test that detected mistakes are formatted correctly."""
        from agents.mistakes_analysis.state import ThesisMistake

        mock_mistakes = [
            ThesisMistake(
                rule_type="字體格式",
                location="第一章",
                explanation="字體不一致",
                suggestion="統一使用相同字體",
                original_content="原始內容",
                modified_content="修改後內容",
            ),
        ]
        mock_mistakes_analyzer.ainvoke.return_value = mock_mistakes

        with patch("db_config.AsyncSessionFactory") as mock_session:
            mock_db = AsyncMock()
            mock_session.return_value.__aenter__.return_value = mock_db
            mock_db.commit = AsyncMock()

            result = await evaluator.evaluate_sample(
                sample=benchmark_sample,
                dataset_root=str(sample_pdf.parent),
            )

        # Check detected_mistakes structure
        assert len(result["detected_mistakes"]) == 1
        mistake = result["detected_mistakes"][0]
        assert mistake["rule_type"] == "字體格式"
        assert mistake["location"] == "第一章"
        assert mistake["explanation"] == "字體不一致"
        assert mistake["suggestion"] == "統一使用相同字體"

    @pytest.mark.asyncio
    async def test_evaluate_sample_multiple_mistakes(
        self,
        evaluator,
        benchmark_sample,
        sample_pdf,
        mock_mistakes_analyzer,
    ):
        """Test evaluation with multiple detected mistakes."""
        from agents.mistakes_analysis.state import ThesisMistake

        mock_mistakes = [
            ThesisMistake(
                rule_type="字體格式",
                location="第一章",
                explanation="字體不一致",
                suggestion="統一字體",
                original_content=None,
                modified_content=None,
            ),
            ThesisMistake(
                rule_type="圖片格式",
                location="第二章",
                explanation="圖片缺少標題",
                suggestion="加上圖片標題",
                original_content=None,
                modified_content=None,
            ),
        ]
        mock_mistakes_analyzer.ainvoke.return_value = mock_mistakes

        with patch("db_config.AsyncSessionFactory") as mock_session:
            mock_db = AsyncMock()
            mock_session.return_value.__aenter__.return_value = mock_db
            mock_db.commit = AsyncMock()

            result = await evaluator.evaluate_sample(
                sample=benchmark_sample,
                dataset_root=str(sample_pdf.parent),
            )

        assert result["success"] is True
        assert len(result["detected_rules"]) == 2
        assert "字體格式" in result["detected_rules"]
        assert "圖片格式" in result["detected_rules"]

    def test_benchmark_user_id_constant(self):
        """Test that BENCHMARK_USER_ID is a valid UUID."""
        assert isinstance(BENCHMARK_USER_ID, UUID)
        assert str(BENCHMARK_USER_ID) == "00000000-0000-0000-0000-000000000001"
