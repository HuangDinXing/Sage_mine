"""Unit tests for BenchmarkEvaluator."""

from unittest.mock import AsyncMock, MagicMock, patch
from uuid import UUID

import pytest

from agents.mistakes_analysis.state import ThesisMistake
from benchmark.dataset import BenchmarkSample, ErrorAnnotation
from benchmark.evaluator import BENCHMARK_USER_ID, BenchmarkEvaluator


async def mock_db_session_generator(session):
    """Helper to create async generator for database session."""
    yield session


def create_mock_db_session(mock_thesis=None):
    """Create a properly configured mock database session.

    Args:
        mock_thesis: Optional mock thesis object to return from queries.
                    If None, a default mock thesis is created.

    Returns:
        AsyncMock: A mock database session with properly configured execute method.
    """
    mock_db = AsyncMock()
    mock_db.commit = AsyncMock()
    mock_db.flush = AsyncMock()
    mock_db.refresh = AsyncMock()
    mock_db.rollback = AsyncMock()

    # Create mock result for execute
    mock_scalars = MagicMock()
    mock_scalars.first.return_value = mock_thesis
    mock_scalars.all.return_value = [mock_thesis] if mock_thesis else []

    mock_result = MagicMock()
    mock_result.scalars.return_value = mock_scalars

    mock_db.execute = AsyncMock(return_value=mock_result)

    return mock_db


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
        self,
        mock_mistakes_analyzer,
        mock_thesis_service,
        mock_upload_service,
    ):
        """Create a BenchmarkEvaluator with mocked dependencies."""
        return BenchmarkEvaluator(
            mistakes_analyzer=mock_mistakes_analyzer,
            thesis_service=mock_thesis_service,
            upload_thesis_service=mock_upload_service,
        )

    @pytest.fixture
    def sample_pdf(self, tmp_path):
        """Create a temporary PDF file for testing."""
        pdf_path = tmp_path / "test.pdf"
        pdf_path.write_bytes(b"%PDF-1.4 test content")
        return pdf_path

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

        # Create a mock thesis for the repository to return
        mock_thesis_obj = MagicMock()
        mock_thesis_obj.id = UUID("12345678-1234-1234-1234-123456789abc")

        # Mock ApplicationContainer database
        with patch("containers.ApplicationContainer") as mock_container:
            mock_db = create_mock_db_session(mock_thesis=mock_thesis_obj)

            mock_database = MagicMock()
            mock_database.get_session = MagicMock(
                return_value=mock_db_session_generator(mock_db),
            )

            mock_container_instance = MagicMock()
            mock_container_instance.database.return_value = mock_database
            mock_container.return_value = mock_container_instance

            result = await evaluator.evaluate_sample(
                sample=benchmark_sample,
                dataset_root=str(sample_pdf.parent),
            )

        # Assertions
        expected_error_count = 2
        assert result.success is True
        assert result.sample_id == "test_001"
        assert len(result.detected_rules) == 1
        assert result.detected_rules[0] == "字體格式"
        assert len(result.expected_rules) == expected_error_count
        assert result.thesis_id is not None
        assert result.error is None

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

        assert result.success is False
        assert result.sample_id == "test_001"
        assert "PDF file not found" in result.error
        assert len(result.detected_rules) == 0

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
            "Database error",
        )

        with patch("containers.ApplicationContainer") as mock_container:
            mock_db = create_mock_db_session()

            mock_database = MagicMock()
            mock_database.get_session = MagicMock(
                return_value=mock_db_session_generator(mock_db),
            )

            mock_container_instance = MagicMock()
            mock_container_instance.database.return_value = mock_database
            mock_container.return_value = mock_container_instance

            result = await evaluator.evaluate_sample(
                sample=benchmark_sample,
                dataset_root=str(sample_pdf.parent),
            )

        assert result.success is False
        assert "Database error" in result.error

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

        # Create a mock thesis for the repository to return
        mock_thesis_obj = MagicMock()
        mock_thesis_obj.id = UUID("12345678-1234-1234-1234-123456789abc")

        with patch("containers.ApplicationContainer") as mock_container:
            mock_db = create_mock_db_session(mock_thesis=mock_thesis_obj)

            mock_database = MagicMock()
            mock_database.get_session = MagicMock(
                return_value=mock_db_session_generator(mock_db),
            )

            mock_container_instance = MagicMock()
            mock_container_instance.database.return_value = mock_database
            mock_container.return_value = mock_container_instance

            result = await evaluator.evaluate_sample(
                sample=benchmark_sample,
                dataset_root=str(sample_pdf.parent),
            )

        assert result.success is False
        assert "Analysis failed" in result.error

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

        # Create a mock thesis for the repository to return
        mock_thesis_obj = MagicMock()
        mock_thesis_obj.id = UUID("12345678-1234-1234-1234-123456789abc")

        with patch("containers.ApplicationContainer") as mock_container:
            mock_db = create_mock_db_session(mock_thesis=mock_thesis_obj)

            mock_database = MagicMock()
            mock_database.get_session = MagicMock(
                return_value=mock_db_session_generator(mock_db),
            )

            mock_container_instance = MagicMock()
            mock_container_instance.database.return_value = mock_database
            mock_container.return_value = mock_container_instance

            result = await evaluator.evaluate_sample(
                sample=benchmark_sample,
                dataset_root=str(sample_pdf.parent),
            )

        expected_error_count = 2
        assert result.success is True
        assert len(result.detected_rules) == 0
        assert len(result.expected_rules) == expected_error_count

    @pytest.mark.asyncio
    async def test_evaluate_sample_benchmark_user_id(
        self,
        evaluator,
        benchmark_sample,
        sample_pdf,
        mock_upload_service,
    ):
        """Test that benchmark user ID is used correctly."""
        # Create a mock thesis for the repository to return
        mock_thesis_obj = MagicMock()
        mock_thesis_obj.id = UUID("12345678-1234-1234-1234-123456789abc")

        with patch("containers.ApplicationContainer") as mock_container:
            mock_db = create_mock_db_session(mock_thesis=mock_thesis_obj)

            mock_database = MagicMock()
            mock_database.get_session = MagicMock(
                return_value=mock_db_session_generator(mock_db),
            )

            mock_container_instance = MagicMock()
            mock_container_instance.database.return_value = mock_database
            mock_container.return_value = mock_container_instance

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

        # Create a mock thesis for the repository to return
        mock_thesis_obj = MagicMock()
        mock_thesis_obj.id = UUID("12345678-1234-1234-1234-123456789abc")

        with patch("containers.ApplicationContainer") as mock_container:
            mock_db = create_mock_db_session(mock_thesis=mock_thesis_obj)

            mock_database = MagicMock()
            mock_database.get_session = MagicMock(
                return_value=mock_db_session_generator(mock_db),
            )

            mock_container_instance = MagicMock()
            mock_container_instance.database.return_value = mock_database
            mock_container.return_value = mock_container_instance

            result = await evaluator.evaluate_sample(
                sample=benchmark_sample,
                dataset_root=str(sample_pdf.parent),
            )

        # Check detected_mistakes structure
        assert len(result.detected_mistakes) == 1
        mistake = result.detected_mistakes[0]
        assert mistake.rule_type == "字體格式"
        assert mistake.location == "第一章"
        assert mistake.explanation == "字體不一致"
        assert mistake.suggestion == "統一使用相同字體"

    @pytest.mark.asyncio
    async def test_evaluate_sample_multiple_mistakes(
        self,
        evaluator,
        benchmark_sample,
        sample_pdf,
        mock_mistakes_analyzer,
    ):
        """Test evaluation with multiple detected mistakes."""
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

        # Create a mock thesis for the repository to return
        mock_thesis_obj = MagicMock()
        mock_thesis_obj.id = UUID("12345678-1234-1234-1234-123456789abc")

        with patch("containers.ApplicationContainer") as mock_container:
            mock_db = create_mock_db_session(mock_thesis=mock_thesis_obj)

            mock_database = MagicMock()
            mock_database.get_session = MagicMock(
                return_value=mock_db_session_generator(mock_db),
            )

            mock_container_instance = MagicMock()
            mock_container_instance.database.return_value = mock_database
            mock_container.return_value = mock_container_instance

            result = await evaluator.evaluate_sample(
                sample=benchmark_sample,
                dataset_root=str(sample_pdf.parent),
            )

        expected_mistake_count = 2
        assert result.success is True
        assert len(result.detected_rules) == expected_mistake_count
        assert "字體格式" in result.detected_rules
        assert "圖片格式" in result.detected_rules

    def test_benchmark_user_id_constant(self):
        """Test that BENCHMARK_USER_ID is a valid UUID."""
        assert isinstance(BENCHMARK_USER_ID, UUID)
        assert str(BENCHMARK_USER_ID) == "00000000-0000-0000-0000-000000000001"
