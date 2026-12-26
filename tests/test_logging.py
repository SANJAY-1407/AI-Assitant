"""Tests for ALEX logging configuration and secret redaction."""

from __future__ import annotations

import io
import logging
from collections.abc import Iterator

import pytest

from alex.core.logging_config import (
    REDACTED_VALUE,
    SecretRedactionFilter,
    configure_logging,
    redact_secrets,
    reset_logging,
)


def _owned_handlers(logger: logging.Logger) -> list[logging.Handler]:
    """Return only handlers created and managed by ALEX logging."""
    return [
        handler
        for handler in logger.handlers
        if getattr(handler, "_alex_owned_handler", False)
    ]


@pytest.fixture
def log_capture() -> Iterator[tuple[str, io.StringIO]]:
    """Provide an isolated logger name and capture stream."""
    logger_name = "alex.tests.logging"
    stream = io.StringIO()
    reset_logging(logger_name)
    try:
        yield logger_name, stream
    finally:
        reset_logging(logger_name)


def test_configure_logging_sets_level_format_and_stream(
    log_capture: tuple[str, io.StringIO],
) -> None:
    logger_name, stream = log_capture

    logger = configure_logging("DEBUG", logger_name=logger_name, stream=stream)

    assert logger is logging.getLogger(logger_name)
    assert logger.level == logging.DEBUG
    assert logger.propagate is False
    owned_handlers = _owned_handlers(logger)
    assert len(owned_handlers) == 1
    handler = owned_handlers[0]
    assert type(handler) is logging.StreamHandler
    assert handler.level == logging.DEBUG
    assert handler.formatter is not None
    assert "%(name)s" in handler.formatter._fmt
    assert "%(levelname)s" in handler.formatter._fmt
    assert "%(message)s" in handler.formatter._fmt

    logger.debug("logging is ready")

    output = stream.getvalue()
    assert output.count("logging is ready") == 1
    assert "| DEBUG | alex.tests.logging | logging is ready" in output


def test_repeated_configuration_does_not_duplicate_handlers_or_lines(
    log_capture: tuple[str, io.StringIO],
) -> None:
    logger_name, stream = log_capture

    first = configure_logging("INFO", logger_name=logger_name, stream=stream)
    second = configure_logging("WARNING", logger_name=logger_name, stream=stream)

    assert first is second
    owned_handlers = _owned_handlers(second)
    assert len(owned_handlers) == 1
    assert second.level == logging.WARNING
    assert owned_handlers[0].level == logging.WARNING

    second.warning("single line")

    output = stream.getvalue()
    assert output.count("single line") == 1
    assert len(_owned_handlers(second)) == 1


def test_owned_filter_instances_are_not_duplicated(
    log_capture: tuple[str, io.StringIO],
) -> None:
    logger_name, stream = log_capture

    configure_logging("INFO", logger_name=logger_name, stream=stream)
    configure_logging("INFO", logger_name=logger_name, stream=stream)

    logger = logging.getLogger(logger_name)
    owned_handlers = _owned_handlers(logger)
    assert len(owned_handlers) == 1
    filters = [
        item
        for item in owned_handlers[0].filters
        if isinstance(item, SecretRedactionFilter)
    ]
    assert len(filters) == 1


def test_explicit_secret_is_redacted_from_logs(
    log_capture: tuple[str, io.StringIO],
) -> None:
    logger_name, stream = log_capture
    secret = "custom-secret-value-42"
    logger = configure_logging(
        "INFO",
        logger_name=logger_name,
        stream=stream,
        secrets=[secret],
    )

    logger.info("Using credential %s for request", secret)

    output = stream.getvalue()
    assert secret not in output
    assert REDACTED_VALUE in output


def test_common_secret_patterns_are_redacted_from_logs(
    log_capture: tuple[str, io.StringIO],
) -> None:
    logger_name, stream = log_capture
    logger = configure_logging("INFO", logger_name=logger_name, stream=stream)
    token_value = "sk-" + "log-secret-1234567890abcdef"

    logger.info("Authorization: Bearer abc.def.ghi-123")
    logger.info("api_key=plain-api-key-value")
    logger.info("password=hunter2")
    logger.info("AI_API_KEY=%s", token_value)
    logger.info("token: another-token-value")

    output = stream.getvalue()
    for leaked in (
        "abc.def.ghi-123",
        "plain-api-key-value",
        "hunter2",
        token_value,
        "another-token-value",
    ):
        assert leaked not in output
    assert output.count(REDACTED_VALUE) >= 5


def test_redact_secrets_handles_supported_patterns() -> None:
    token_value = "sk-" + "1234567890abcdefghijkl"
    text = (
        "password=secret-pass; Authorization: Bearer aaa.bbb.ccc; "
        f"key={token_value}"
    )

    redacted = redact_secrets(text, ["secret-pass"])

    assert "secret-pass" not in redacted
    assert "aaa.bbb.ccc" not in redacted
    assert token_value not in redacted
    assert redacted.count(REDACTED_VALUE) >= 3


def test_filter_redacts_formatted_arguments() -> None:
    token_value = "sk-" + "arg-secret-1234567890abcdef"
    record = logging.LogRecord(
        name="alex.tests",
        level=logging.INFO,
        pathname=__file__,
        lineno=1,
        msg="API key is %s",
        args=(token_value,),
        exc_info=None,
    )
    record_filter = SecretRedactionFilter((token_value,))

    assert record_filter.filter(record) is True
    assert token_value not in record.getMessage()
    assert REDACTED_VALUE in record.getMessage()


def test_invalid_log_level_is_rejected(log_capture: tuple[str, io.StringIO]) -> None:
    logger_name, stream = log_capture

    with pytest.raises(ValueError, match="Unknown log level"):
        configure_logging("NOT_A_LEVEL", logger_name=logger_name, stream=stream)
