"""Unit tests for utils.logging_config module.

Tests structlog configuration, processor pipeline, environment variable handling,
and actual logging output behavior.
"""

import json
import logging
import os
from io import StringIO
from unittest.mock import patch

import structlog

from utils.logging_config import (
    add_logger_name,
    configure_structlog,
    configure_third_party_loggers,
    get_logger,
    get_processors,
    setup_logging,
)


class TestAddLoggerName:
    """Test custom add_logger_name processor."""

    def test_add_logger_name_adds_logger_field(self) -> None:
        """Test that add_logger_name adds logger field to event dict."""

        class MockLogger:
            name = "test.module"

        event_dict = {"event": "test_event", "key": "value"}
        result = add_logger_name(MockLogger(), "info", event_dict)

        assert result["logger"] == "test.module"
        assert result["event"] == "test_event"
        assert result["key"] == "value"

    def test_add_logger_name_preserves_existing_fields(self) -> None:
        """Test that existing fields are not overwritten."""

        class MockLogger:
            name = "test.module"

        event_dict = {
            "event": "test_event",
            "request_id": "123",
            "user_id": "456",
            "nested": {"key": "value"},
        }
        result = add_logger_name(MockLogger(), "info", event_dict)

        assert result["logger"] == "test.module"
        assert result["request_id"] == "123"
        assert result["user_id"] == "456"
        assert result["nested"] == {"key": "value"}


class TestGetProcessors:
    """Test processor pipeline configuration."""

    def test_get_processors_returns_expected_pipeline(self) -> None:
        """Test processor pipeline contains expected processors in order."""
        processors = get_processors()

        assert isinstance(processors, list)
        assert len(processors) == 5  # noqa: PLR2004

        # Verify processor order (not by string matching, but by checking the actual functions)
        assert processors[0] == structlog.contextvars.merge_contextvars
        assert processors[1] == add_logger_name
        assert processors[2] == structlog.processors.add_log_level
        assert isinstance(processors[3], structlog.processors.TimeStamper)
        assert processors[4] == structlog.stdlib.ProcessorFormatter.wrap_for_formatter


class TestConfigureStructlog:
    """Test structlog configuration and actual logging behavior."""

    def test_configure_structlog_json_mode_produces_json(self) -> None:
        """Test that JSON mode actually produces JSON output."""
        # Capture log output
        log_stream = StringIO()

        # Configure with JSON mode
        configure_structlog(use_json=True, log_level=logging.INFO)

        # Get the formatter that configure_structlog set up and use it with our stream
        root_logger = logging.getLogger()
        formatter = root_logger.handlers[0].formatter

        # Replace handler with one that uses our stream but keeps the formatter
        root_logger.handlers.clear()
        handler = logging.StreamHandler(log_stream)
        handler.setFormatter(formatter)
        root_logger.addHandler(handler)

        # Log a message
        logger = get_logger("test.json")
        logger.info("test_message", key="value", count=42)

        # Get output and verify it's valid JSON
        log_output = log_stream.getvalue().strip()
        log_data = json.loads(log_output)

        assert log_data["event"] == "test_message"
        assert log_data["key"] == "value"
        assert log_data["count"] == 42  # noqa: PLR2004
        assert log_data["level"] == "info"
        assert "timestamp" in log_data

    def test_configure_structlog_console_mode(self) -> None:
        """Test that console mode produces readable output."""
        log_stream = StringIO()

        configure_structlog(use_json=False, log_level=logging.INFO)

        root_logger = logging.getLogger()
        formatter = root_logger.handlers[0].formatter
        root_logger.handlers.clear()
        handler = logging.StreamHandler(log_stream)
        handler.setFormatter(formatter)
        root_logger.addHandler(handler)

        logger = get_logger("test.console")
        logger.info("test_message", key="value")

        log_output = log_stream.getvalue()

        # Console mode should contain the message and key-value pairs
        assert "test_message" in log_output
        assert "key" in log_output
        assert "value" in log_output

    def test_log_level_filtering_works(self) -> None:
        """Test that log level filtering actually filters messages."""
        log_stream = StringIO()

        # Set to WARNING level
        configure_structlog(use_json=True, log_level=logging.WARNING)

        root_logger = logging.getLogger()
        formatter = root_logger.handlers[0].formatter
        root_logger.handlers.clear()
        handler = logging.StreamHandler(log_stream)
        handler.setFormatter(formatter)
        root_logger.addHandler(handler)

        logger = get_logger("test.level")

        # These should be filtered out
        logger.debug("debug_message")
        logger.info("info_message")

        # This should appear
        logger.warning("warning_message")

        log_output = log_stream.getvalue()

        assert "debug_message" not in log_output
        assert "info_message" not in log_output
        assert "warning_message" in log_output


class TestConfigureThirdPartyLoggers:
    """Test third-party logger configuration."""

    def test_configure_third_party_loggers_sets_warning_level(self) -> None:
        """Test that third-party loggers are set to WARNING level."""
        configure_third_party_loggers()

        assert logging.getLogger("httpx").level == logging.WARNING
        assert logging.getLogger("httpcore").level == logging.WARNING
        assert logging.getLogger("urllib3").level == logging.WARNING
        assert logging.getLogger("chromadb").level == logging.WARNING

    def test_configure_alembic_logger(self) -> None:
        """Test that alembic logger is configured to propagate."""
        configure_third_party_loggers()

        alembic_logger = logging.getLogger("alembic")
        assert alembic_logger.propagate is True
        assert alembic_logger.level == logging.INFO


class TestSetupLogging:
    """Test setup_logging function with environment variables."""

    def test_setup_logging_respects_log_json_env_var(self) -> None:
        """Test that LOG_JSON environment variable enables JSON mode."""
        log_stream = StringIO()

        with patch.dict(os.environ, {"LOG_JSON": "1"}, clear=True):
            setup_logging()

            # Replace handler to capture output
            root_logger = logging.getLogger()
            formatter = root_logger.handlers[0].formatter
            root_logger.handlers.clear()
            handler = logging.StreamHandler(log_stream)
            handler.setFormatter(formatter)
            root_logger.addHandler(handler)

            logger = get_logger("test.env.json")
            logger.info("test_message", key="value")

            log_output = log_stream.getvalue().strip()

            # Should be valid JSON
            log_data = json.loads(log_output)
            assert log_data["event"] == "test_message"
            assert log_data["key"] == "value"

    def test_setup_logging_respects_log_level_env_var(self) -> None:
        """Test that LOG_LEVEL environment variable sets log level."""
        log_stream = StringIO()

        with patch.dict(os.environ, {"LOG_LEVEL": "ERROR"}, clear=True):
            setup_logging()

            root_logger = logging.getLogger()
            formatter = root_logger.handlers[0].formatter
            root_logger.handlers.clear()
            handler = logging.StreamHandler(log_stream)
            handler.setFormatter(formatter)
            root_logger.addHandler(handler)

            logger = get_logger("test.env.level")

            # These should be filtered
            logger.info("info_message")
            logger.warning("warning_message")

            # This should appear
            logger.error("error_message")

            log_output = log_stream.getvalue()

            assert "info_message" not in log_output
            assert "warning_message" not in log_output
            assert "error_message" in log_output

    def test_setup_logging_default_values(self) -> None:
        """Test setup with no environment variables uses defaults."""
        with patch.dict(os.environ, {}, clear=True):
            setup_logging(level=logging.INFO)

            root_logger = logging.getLogger()
            # Should be INFO or lower
            assert root_logger.level <= logging.INFO


class TestGetLogger:
    """Test get_logger function."""

    def test_get_logger_returns_bound_logger(self) -> None:
        """Test that get_logger returns a BoundLogger with expected methods."""
        logger = get_logger("my.module")

        # Logger can be BoundLogger or BoundLoggerLazyProxy depending on configuration state
        assert hasattr(logger, "info")
        assert hasattr(logger, "debug")
        assert hasattr(logger, "warning")
        assert hasattr(logger, "error")
        assert hasattr(logger, "bind")
        assert callable(logger.info)
        assert callable(logger.debug)
        assert callable(logger.warning)
        assert callable(logger.error)
        assert callable(logger.bind)


class TestContextBinding:
    """Test context variable binding and output."""

    def test_context_binding_appears_in_output(self) -> None:
        """Test that bound context variables appear in log output."""
        log_stream = StringIO()

        configure_structlog(use_json=True, log_level=logging.INFO)

        root_logger = logging.getLogger()
        formatter = root_logger.handlers[0].formatter
        root_logger.handlers.clear()
        handler = logging.StreamHandler(log_stream)
        handler.setFormatter(formatter)
        root_logger.addHandler(handler)

        try:
            # Bind context using contextvars
            structlog.contextvars.bind_contextvars(
                request_id="req-123",
                user_id="user-456",
            )

            logger = get_logger("test.context")
            logger.info("test_message")

            log_output = log_stream.getvalue().strip()
            log_data = json.loads(log_output)

            # Context should be in output
            assert log_data["request_id"] == "req-123"
            assert log_data["user_id"] == "user-456"
            assert log_data["event"] == "test_message"

        finally:
            structlog.contextvars.clear_contextvars()

    def test_logger_bind_appears_in_output(self) -> None:
        """Test that logger.bind() adds context to output."""
        log_stream = StringIO()

        configure_structlog(use_json=True, log_level=logging.INFO)

        root_logger = logging.getLogger()
        formatter = root_logger.handlers[0].formatter
        root_logger.handlers.clear()
        handler = logging.StreamHandler(log_stream)
        handler.setFormatter(formatter)
        root_logger.addHandler(handler)

        logger = get_logger("test.bind")
        bound_logger = logger.bind(thesis_id="thesis-789", status="processing")
        bound_logger.info("processing_started")

        log_output = log_stream.getvalue().strip()
        log_data = json.loads(log_output)

        assert log_data["thesis_id"] == "thesis-789"
        assert log_data["status"] == "processing"
        assert log_data["event"] == "processing_started"

    def test_context_clearing(self) -> None:
        """Test that clearing context removes it from subsequent logs."""
        log_stream = StringIO()

        configure_structlog(use_json=True, log_level=logging.INFO)

        root_logger = logging.getLogger()
        formatter = root_logger.handlers[0].formatter
        root_logger.handlers.clear()
        handler = logging.StreamHandler(log_stream)
        handler.setFormatter(formatter)
        root_logger.addHandler(handler)

        try:
            # Bind context
            structlog.contextvars.bind_contextvars(request_id="req-123")

            logger = get_logger("test.clear")
            logger.info("with_context")

            # Clear context
            structlog.contextvars.clear_contextvars()

            logger.info("without_context")

            log_output = log_stream.getvalue().strip()
            lines = log_output.split("\n")

            # First log should have context
            first_log = json.loads(lines[0])
            assert first_log["request_id"] == "req-123"

            # Second log should not have context
            second_log = json.loads(lines[1])
            assert "request_id" not in second_log

        finally:
            structlog.contextvars.clear_contextvars()


class TestExceptionLogging:
    """Test exception logging behavior."""

    def test_exception_logging_includes_traceback(self) -> None:
        """Test that logger.exception() includes exception info."""
        log_stream = StringIO()

        configure_structlog(use_json=True, log_level=logging.INFO)

        root_logger = logging.getLogger()
        root_logger.handlers.clear()
        handler = logging.StreamHandler(log_stream)
        root_logger.addHandler(handler)

        logger = get_logger("test.exception")

        try:
            msg = "Test error"
            raise ValueError(msg)  # noqa: TRY301
        except ValueError:
            logger.exception("operation_failed", operation="test")

        log_output = log_stream.getvalue()

        # Should contain exception information
        assert "operation_failed" in log_output
        assert "ValueError" in log_output
        assert "Test error" in log_output


class TestIntegration:
    """Integration tests for complete logging flow."""

    def test_full_logging_flow_with_context(self) -> None:
        """Test complete logging flow with multiple context variables."""
        log_stream = StringIO()

        with patch.dict(os.environ, {"LOG_JSON": "1"}, clear=True):
            setup_logging(level=logging.INFO)

            root_logger = logging.getLogger()
            formatter = root_logger.handlers[0].formatter
            root_logger.handlers.clear()
            handler = logging.StreamHandler(log_stream)
            handler.setFormatter(formatter)
            root_logger.addHandler(handler)

            try:
                structlog.contextvars.bind_contextvars(
                    request_id="req-123",
                    user_id="user-456",
                )

                logger = get_logger("test.integration")
                bound_logger = logger.bind(thesis_id="thesis-789")

                bound_logger.info("processing_started", operation="test", count=10)
                bound_logger.info("processing_completed", duration_ms=123.45)

                log_output = log_stream.getvalue().strip()
                lines = log_output.split("\n")

                # Verify first log
                first_log = json.loads(lines[0])
                assert first_log["request_id"] == "req-123"
                assert first_log["user_id"] == "user-456"
                assert first_log["thesis_id"] == "thesis-789"
                assert first_log["event"] == "processing_started"
                assert first_log["operation"] == "test"
                assert first_log["count"] == 10  # noqa: PLR2004

                # Verify second log
                second_log = json.loads(lines[1])
                assert second_log["request_id"] == "req-123"
                assert second_log["user_id"] == "user-456"
                assert second_log["thesis_id"] == "thesis-789"
                assert second_log["event"] == "processing_completed"
                assert second_log["duration_ms"] == 123.45  # noqa: PLR2004

            finally:
                structlog.contextvars.clear_contextvars()
