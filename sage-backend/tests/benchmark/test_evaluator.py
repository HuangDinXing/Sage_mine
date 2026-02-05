"""Unit tests for BenchmarkEvaluator."""

import tempfile
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import UUID

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from benchmark.dataset import BenchmarkSample, ErrorAnnotation
from benchmark.evaluator import BENCHMARK_USER_ID, BenchmarkEvaluator
from models.analysis_task import ThesisMistake
from models.db import Thesis as DBThesis
from models.db import User
from models.thesis.format import ThesisFormatResponse
from models.thesis.thesis import ThesisResponse


def create_mock_thesis() -> ThesisResponse:
    """Create a properly structured mock thesis that can pass Pydantic validation."""
    thesis_id = UUID("12345678-1234-1234-1234-123456789abc")
    format_id = UUID("87654321-4321-4321-4321-cba987654321")

    # Create a proper ThesisFormat object
    format_settings = ThesisFormatResponse(
        id=format_id,
        thesis_id=thesis_id,
        template_name="thesis",
        csl_style="ieee",
        figure_caption_prefix="Figure",
        table_caption_prefix="Table",
        equation_prefix="Equation",
        created_at=datetime.now(UTC),
        updated_at=datetime.now(UTC),
    )

    # Create a proper Thesis object
    return ThesisResponse(
        id=thesis_id,
        title="Test Thesis",
        content="Test content",
        pdf_path=str(Path(tempfile.gettempdir()) / "test_thesis.pdf"),
        authors=[],
        keywords=[],
        references=[],
        format_settings=format_settings,
        analysis_task=None,
        created_at=datetime.now(UTC),
        updated_at=datetime.now(UTC),
    )


@pytest.fixture(autouse=True)
def patch_thesis_repository_update(monkeypatch: pytest.MonkeyPatch) -> None:
    """Auto-patch ThesisRepository.update to return a pydantic Thesis model.

    This prevents tests from triggering ORM lazy-loading (which can require
    greenlet context) when converting to pydantic models.
    """

    async def _fake_update(_self: Any, **_kwargs: Any) -> ThesisResponse:
        return create_mock_thesis()

    monkeypatch.setattr(
        "repositories.thesis_repository.ThesisRepository.update",
        _fake_update,
    )


class TestBenchmarkEvaluator:
    """Test suite for BenchmarkEvaluator."""

    @pytest.fixture
    def mock_mistakes_analyzer(self) -> AsyncMock:
        """Create a mock MistakesAnalyzer."""
        analyzer = AsyncMock()
        analyzer.ainvoke = AsyncMock(return_value=[])
        return analyzer

    @pytest.fixture
    def mock_thesis_service(self) -> MagicMock:
        """Create a mock ThesisService."""
        return MagicMock()

    @pytest.fixture
    def mock_upload_service(self) -> MagicMock:
        """Create a mock UploadThesisService."""
        service = MagicMock()

        # Mock upload method
        mock_thesis = MagicMock()
        mock_thesis.id = UUID("12345678-1234-1234-1234-123456789abc")
        service.upload = AsyncMock(return_value=mock_thesis)

        return service

    @pytest.fixture
    def mock_config(self) -> MagicMock:
        """Create a mock Config."""
        config = MagicMock()
        config.api_key = "test-api-key"
        config.medium_llm_model = "gemini-1.5-flash"
        config.embedding_model = "text-embedding-004"
        return config

    @pytest.fixture
    def mock_database(self) -> MagicMock:
        """Create a mock Database."""
        return MagicMock()

    @pytest.fixture
    def evaluator(
        self,
        mock_mistakes_analyzer: AsyncMock,
        mock_thesis_service: MagicMock,
        mock_upload_service: MagicMock,
        mock_config: MagicMock,
        mock_database: MagicMock,
    ) -> BenchmarkEvaluator:
        """Create a BenchmarkEvaluator with mocked dependencies."""
        return BenchmarkEvaluator(
            mistakes_analyzer=mock_mistakes_analyzer,
            thesis_service=mock_thesis_service,
            upload_thesis_service=mock_upload_service,
            config=mock_config,
            database=mock_database,
        )

    @pytest.fixture
    def sample_pdf(self, tmp_path: Path) -> Path:
        """Create a temporary PDF file for testing."""
        pdf_path = tmp_path / "test.pdf"
        pdf_path.write_bytes(b"%PDF-1.4 test content")
        return pdf_path

    @pytest.fixture
    def benchmark_sample(self) -> BenchmarkSample:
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
    async def test_evaluate_sample_success(  # noqa: PLR0913
        self,
        evaluator: BenchmarkEvaluator,
        benchmark_sample: BenchmarkSample,
        sample_pdf: Path,
        mock_mistakes_analyzer: AsyncMock,
        mock_upload_service: MagicMock,
        test_session: AsyncSession,
        test_user: User,
    ) -> None:
        """Test successful sample evaluation."""
        # Setup mock return values
        mock_mistakes = [
            ThesisMistake(
                rule_type="字體格式",
                location="第一章",
                explanation="字體不一致",
                suggestion="統一使用相同字體",
            ),
        ]
        mock_mistakes_analyzer.ainvoke.return_value = mock_mistakes

        # Mock ApplicationContainer database to yield the real test session
        with (
            patch("containers.ApplicationContainer") as mock_container,
            patch(
                "benchmark.evaluator.ThesisVector",
            ),
        ):
            mock_database = MagicMock()

            @asynccontextmanager
            async def mock_get_session() -> AsyncGenerator[AsyncSession]:
                yield test_session

            mock_database.get_session = mock_get_session

            # Mock config with proper api_key
            mock_config = MagicMock()
            mock_config.api_key = "test-api-key"
            mock_config.chroma_host = "localhost"
            mock_config.environment = "testing"

            # Mock notification
            mock_notification = MagicMock()

            mock_container_instance = MagicMock()
            mock_container_instance.database.return_value = mock_database
            mock_container_instance.config.return_value = mock_config
            mock_container_instance.notification.return_value = mock_notification
            mock_container.return_value = mock_container_instance

            # Insert a thesis row matching the upload service's expected id
            db_thesis = DBThesis(
                id=UUID("12345678-1234-1234-1234-123456789abc"),
                title="Test Thesis",
                content="Test content",
                user_id=test_user.id,
            )
            test_session.add(db_thesis)
            await test_session.commit()
            await test_session.refresh(db_thesis)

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
        mock_upload_service.upload.assert_called_once()
        mock_mistakes_analyzer.ainvoke.assert_called_once()

    @pytest.mark.asyncio
    async def test_evaluate_sample_pdf_not_found(
        self,
        evaluator: BenchmarkEvaluator,
        benchmark_sample: BenchmarkSample,
    ) -> None:
        """Test evaluation when PDF file doesn't exist."""
        result = await evaluator.evaluate_sample(
            sample=benchmark_sample,
            dataset_root="/nonexistent/path",
        )

        assert result.success is False
        assert result.sample_id == "test_001"
        assert result.error is not None
        assert "PDF file not found" in result.error
        assert len(result.detected_rules) == 0

    @pytest.mark.asyncio
    async def test_evaluate_sample_upload_failure(
        self,
        evaluator: BenchmarkEvaluator,
        benchmark_sample: BenchmarkSample,
        sample_pdf: Path,
        mock_upload_service: MagicMock,
        test_session: AsyncSession,
    ) -> None:
        """Test evaluation when thesis upload fails."""
        # Mock upload service to raise exception
        mock_upload_service.upload.side_effect = Exception(
            "Database error",
        )

        with patch("containers.ApplicationContainer") as mock_container:
            mock_database = MagicMock()

            @asynccontextmanager
            async def mock_get_session() -> AsyncGenerator[AsyncSession]:
                yield test_session

            mock_database.get_session = mock_get_session

            mock_container_instance = MagicMock()
            mock_container_instance.database.return_value = mock_database
            mock_container.return_value = mock_container_instance

            result = await evaluator.evaluate_sample(
                sample=benchmark_sample,
                dataset_root=str(sample_pdf.parent),
            )

        assert result.success is False
        assert result.error is not None
        assert "Database error" in result.error

    @pytest.mark.asyncio
    async def test_evaluate_sample_analyzer_failure(  # noqa: PLR0913
        self,
        evaluator: BenchmarkEvaluator,
        benchmark_sample: BenchmarkSample,
        sample_pdf: Path,
        mock_mistakes_analyzer: AsyncMock,
        test_session: AsyncSession,
        test_user: User,
    ) -> None:
        """Test evaluation when mistakes analyzer fails."""
        # Mock analyzer to raise exception
        mock_mistakes_analyzer.ainvoke.side_effect = Exception("Analysis failed")

        with (
            patch("containers.ApplicationContainer") as mock_container,
            patch(
                "benchmark.evaluator.ThesisVector",
            ),
        ):
            mock_database = MagicMock()

            @asynccontextmanager
            async def mock_get_session() -> AsyncGenerator[AsyncSession]:
                yield test_session

            mock_database.get_session = mock_get_session

            # Mock config with proper api_key
            mock_config = MagicMock()
            mock_config.api_key = "test-api-key"
            mock_config.chroma_host = "localhost"
            mock_config.environment = "testing"

            # Mock notification
            mock_notification = MagicMock()

            mock_container_instance = MagicMock()
            mock_container_instance.database.return_value = mock_database
            mock_container_instance.config.return_value = mock_config
            mock_container_instance.notification.return_value = mock_notification
            mock_container.return_value = mock_container_instance

            # Insert thesis row matching expected upload id
            db_thesis = DBThesis(
                id=UUID("12345678-1234-1234-1234-123456789abc"),
                title="Test Thesis",
                content="Test content",
                user_id=test_user.id,
            )
            test_session.add(db_thesis)
            await test_session.commit()
            await test_session.refresh(db_thesis)

            result = await evaluator.evaluate_sample(
                sample=benchmark_sample,
                dataset_root=str(sample_pdf.parent),
            )

        assert result.success is False
        assert result.error is not None
        assert "Analysis failed" in result.error

    @pytest.mark.asyncio
    async def test_evaluate_sample_no_mistakes_found(  # noqa: PLR0913
        self,
        evaluator: BenchmarkEvaluator,
        benchmark_sample: BenchmarkSample,
        sample_pdf: Path,
        mock_mistakes_analyzer: AsyncMock,
        test_session: AsyncSession,
        test_user: User,
    ) -> None:
        """Test evaluation when no mistakes are detected."""
        mock_mistakes_analyzer.ainvoke.return_value = []

        with (
            patch("containers.ApplicationContainer") as mock_container,
            patch(
                "benchmark.evaluator.ThesisVector",
            ),
        ):
            mock_database = MagicMock()

            @asynccontextmanager
            async def mock_get_session() -> AsyncGenerator[AsyncSession]:
                yield test_session

            mock_database.get_session = mock_get_session

            # Mock config with proper api_key
            mock_config = MagicMock()
            mock_config.api_key = "test-api-key"
            mock_config.chroma_host = "localhost"
            mock_config.environment = "testing"

            # Mock notification
            mock_notification = MagicMock()

            mock_container_instance = MagicMock()
            mock_container_instance.database.return_value = mock_database
            mock_container_instance.config.return_value = mock_config
            mock_container_instance.notification.return_value = mock_notification
            mock_container.return_value = mock_container_instance

            # Insert thesis row matching expected upload id
            db_thesis = DBThesis(
                id=UUID("12345678-1234-1234-1234-123456789abc"),
                title="Test Thesis",
                content="Test content",
                user_id=test_user.id,
            )
            test_session.add(db_thesis)
            await test_session.commit()
            await test_session.refresh(db_thesis)

            result = await evaluator.evaluate_sample(
                sample=benchmark_sample,
                dataset_root=str(sample_pdf.parent),
            )

        expected_error_count = 2
        assert result.success is True
        assert len(result.detected_rules) == 0
        assert len(result.expected_rules) == expected_error_count

    @pytest.mark.asyncio
    async def test_evaluate_sample_benchmark_user_id(  # noqa: PLR0913
        self,
        evaluator: BenchmarkEvaluator,
        benchmark_sample: BenchmarkSample,
        sample_pdf: Path,
        mock_upload_service: MagicMock,
        test_session: AsyncSession,
        test_user: User,
    ) -> None:
        """Test that benchmark user ID is used correctly."""

        with patch("containers.ApplicationContainer") as mock_container:
            mock_database = MagicMock()

            @asynccontextmanager
            async def mock_get_session() -> AsyncGenerator[AsyncSession]:
                yield test_session

            mock_database.get_session = mock_get_session

            mock_container_instance = MagicMock()
            mock_container_instance.database.return_value = mock_database
            mock_container.return_value = mock_container_instance

            # Insert thesis row matching upload id
            db_thesis = DBThesis(
                id=UUID("12345678-1234-1234-1234-123456789abc"),
                title="Test Thesis",
                content="Test content",
                user_id=test_user.id,
            )
            test_session.add(db_thesis)
            await test_session.commit()
            await test_session.refresh(db_thesis)

            await evaluator.evaluate_sample(
                sample=benchmark_sample,
                dataset_root=str(sample_pdf.parent),
            )

        # Verify BENCHMARK_USER_ID was used
        call_args = mock_upload_service.upload.call_args
        assert call_args.kwargs["user_id"] == BENCHMARK_USER_ID

    @pytest.mark.asyncio
    async def test_evaluate_sample_detected_mistakes_format(  # noqa: PLR0913
        self,
        evaluator: BenchmarkEvaluator,
        benchmark_sample: BenchmarkSample,
        sample_pdf: Path,
        mock_mistakes_analyzer: AsyncMock,
        test_session: AsyncSession,
        test_user: User,
    ) -> None:
        """Test that detected mistakes are formatted correctly."""
        mock_mistakes = [
            ThesisMistake(
                rule_type="字體格式",
                location="第一章",
                explanation="字體不一致",
                suggestion="統一使用相同字體",
            ),
        ]
        mock_mistakes_analyzer.ainvoke.return_value = mock_mistakes

        with (
            patch("containers.ApplicationContainer") as mock_container,
            patch(
                "benchmark.evaluator.ThesisVector",
            ),
        ):
            mock_database = MagicMock()

            @asynccontextmanager
            async def mock_get_session() -> AsyncGenerator[AsyncSession]:
                yield test_session

            mock_database.get_session = mock_get_session

            # Mock config with proper api_key
            mock_config = MagicMock()
            mock_config.api_key = "test-api-key"
            mock_config.chroma_host = "localhost"
            mock_config.environment = "testing"

            # Mock notification
            mock_notification = MagicMock()

            mock_container_instance = MagicMock()
            mock_container_instance.database.return_value = mock_database
            mock_container_instance.config.return_value = mock_config
            mock_container_instance.notification.return_value = mock_notification
            mock_container.return_value = mock_container_instance

            # Insert thesis row matching expected upload id
            db_thesis = DBThesis(
                id=UUID("12345678-1234-1234-1234-123456789abc"),
                title="Test Thesis",
                content="Test content",
                user_id=test_user.id,
            )
            test_session.add(db_thesis)
            await test_session.commit()
            await test_session.refresh(db_thesis)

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
    async def test_evaluate_sample_multiple_mistakes(  # noqa: PLR0913
        self,
        evaluator: BenchmarkEvaluator,
        benchmark_sample: BenchmarkSample,
        sample_pdf: Path,
        mock_mistakes_analyzer: AsyncMock,
        test_session: AsyncSession,
        test_user: User,
    ) -> None:
        """Test evaluation with multiple detected mistakes."""
        mock_mistakes = [
            ThesisMistake(
                rule_type="字體格式",
                location="第一章",
                explanation="字體不一致",
                suggestion="統一字體",
            ),
            ThesisMistake(
                rule_type="圖片格式",
                location="第二章",
                explanation="圖片缺少標題",
                suggestion="加上圖片標題",
            ),
        ]
        mock_mistakes_analyzer.ainvoke.return_value = mock_mistakes

        with (
            patch("containers.ApplicationContainer") as mock_container,
            patch(
                "benchmark.evaluator.ThesisVector",
            ),
        ):
            mock_database = MagicMock()

            @asynccontextmanager
            async def mock_get_session() -> AsyncGenerator[AsyncSession]:
                yield test_session

            mock_database.get_session = mock_get_session

            # Mock config with proper api_key
            mock_config = MagicMock()
            mock_config.api_key = "test-api-key"
            mock_config.chroma_host = "localhost"
            mock_config.environment = "testing"

            # Mock notification
            mock_notification = MagicMock()

            mock_container_instance = MagicMock()
            mock_container_instance.database.return_value = mock_database
            mock_container_instance.config.return_value = mock_config
            mock_container_instance.notification.return_value = mock_notification
            mock_container.return_value = mock_container_instance

            # Insert thesis row matching expected upload id
            db_thesis = DBThesis(
                id=UUID("12345678-1234-1234-1234-123456789abc"),
                title="Test Thesis",
                content="Test content",
                user_id=test_user.id,
            )
            test_session.add(db_thesis)
            await test_session.commit()
            await test_session.refresh(db_thesis)

            result = await evaluator.evaluate_sample(
                sample=benchmark_sample,
                dataset_root=str(sample_pdf.parent),
            )

        expected_mistake_count = 2
        assert result.success is True
        assert len(result.detected_rules) == expected_mistake_count
        assert "字體格式" in result.detected_rules
        assert "圖片格式" in result.detected_rules

    def test_benchmark_user_id_constant(self) -> None:
        """Test that BENCHMARK_USER_ID is a valid UUID."""
        assert isinstance(BENCHMARK_USER_ID, UUID)
        assert str(BENCHMARK_USER_ID) == "00000000-0000-0000-0000-000000000001"
