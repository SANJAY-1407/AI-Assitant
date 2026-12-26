"""Centralized logging configuration for ALEX.

Logging uses Python's standard :mod:`logging` package with one console handler
owned by the selected ALEX logger. Repeated configuration calls reuse that
handler so log lines are never duplicated. No log files are created.
"""

from __future__ import annotations

import logging
import re
import sys
from collections.abc import Iterable
from typing import Final, TextIO

DEFAULT_LOGGER_NAME: Final[str] = "alex"
DEFAULT_LOG_FORMAT: Final[str] = "%(asctime)s | %(levelname)s | %(name)s | %(message)s"
DEFAULT_DATE_FORMAT: Final[str] = "%Y-%m-%d %H:%M:%S"
REDACTED_VALUE: Final[str] = "[REDACTED]"

_BEARER_TOKEN_PATTERN: Final[re.Pattern[str]] = re.compile(
    r"(?i)\bBearer\s+[A-Za-z0-9._~+/=-]+"
)
_SECRET_ASSIGNMENT_PATTERN: Final[re.Pattern[str]] = re.compile(
    r"""(?ix)
    (["']?
     [A-Za-z0-9_.-]*?
     (?:password|passwd|pwd|secret|token|api[_-]?key|authorization)
     ["']?
     \s*[=:]\s*
     ["']?)
    ([^\s,;}"']+)
    """
)
_TOKEN_PATTERN: Final[re.Pattern[str]] = re.compile(
    r"(?:\bsk-[A-Za-z0-9_-]{16,}\b|\bAIza[0-9A-Za-z_-]{20,}\b|"
    r"\bghp_[A-Za-z0-9]{20,}\b|\bxox[baprs]-[A-Za-z0-9-]{10,}\b)"
)


def redact_secrets(text: str, secrets: Iterable[str] = ()) -> str:
    """Return ``text`` with supplied and common credential patterns redacted."""
    redacted = text
    explicit_secrets = sorted(
        {str(secret) for secret in secrets if secret},
        key=len,
        reverse=True,
    )
    for secret in explicit_secrets:
        redacted = redacted.replace(secret, REDACTED_VALUE)

    redacted = _BEARER_TOKEN_PATTERN.sub(f"Bearer {REDACTED_VALUE}", redacted)
    redacted = _SECRET_ASSIGNMENT_PATTERN.sub(
        lambda match: f"{match.group(1)}{REDACTED_VALUE}",
        redacted,
    )
    redacted = _TOKEN_PATTERN.sub(REDACTED_VALUE, redacted)
    return redacted


class SecretRedactionFilter(logging.Filter):
    """Logging filter that masks secrets before records reach handlers."""

    def __init__(self, secrets: Iterable[str] | None = None, name: str = "") -> None:
        super().__init__(name)
        self._secrets: list[str] = []
        self.add_secrets(secrets or ())

    def add_secrets(self, secrets: Iterable[str]) -> None:
        """Register additional explicit secret values to redact."""
        for secret in secrets:
            value = str(secret)
            if value and value not in self._secrets:
                self._secrets.append(value)

    def filter(self, record: logging.LogRecord) -> bool:
        """Redact message content while preserving the log record."""
        try:
            message = record.getMessage()
        except Exception:
            message = str(record.msg)
        record.msg = redact_secrets(message, self._secrets)
        record.args = None
        return True


def _resolve_level(level: str | int) -> int:
    """Convert a level name or numeric level to a logging level integer."""
    if isinstance(level, bool):
        raise ValueError("Log level must be a level name or integer, not bool.")
    if isinstance(level, int):
        return level
    normalized = str(level).strip().upper()
    levels = logging.getLevelNamesMapping()
    if normalized not in levels:
        raise ValueError(f"Unknown log level: {level!r}")
    return levels[normalized]


def configure_logging(
    level: str | int = "INFO",
    *,
    logger_name: str = DEFAULT_LOGGER_NAME,
    stream: TextIO | None = None,
    secrets: Iterable[str] | None = None,
) -> logging.Logger:
    """Configure and return an ALEX logger with one console handler.

    Args:
        level: Logging level name or numeric level.
        logger_name: Logger to configure; defaults to the ``alex`` logger.
        stream: Optional output stream used when the handler is first created.
        secrets: Optional explicit secret values to redact from log messages.

    Returns:
        The configured :class:`logging.Logger`.
    """
    resolved_level = _resolve_level(level)
    logger = logging.getLogger(logger_name)
    logger.setLevel(resolved_level)
    logger.propagate = False

    owned_handlers = [
        handler
        for handler in logger.handlers
        if getattr(handler, "_alex_owned_handler", False)
    ]
    if owned_handlers:
        handler = owned_handlers[0]
        for duplicate in owned_handlers[1:]:
            logger.removeHandler(duplicate)
            duplicate.close()
    else:
        handler = logging.StreamHandler(stream if stream is not None else sys.stderr)
        setattr(handler, "_alex_owned_handler", True)
        logger.addHandler(handler)

    handler.setLevel(resolved_level)
    handler.setFormatter(logging.Formatter(DEFAULT_LOG_FORMAT, DEFAULT_DATE_FORMAT))

    redaction_filter = next(
        (item for item in handler.filters if isinstance(item, SecretRedactionFilter)),
        None,
    )
    if redaction_filter is None:
        redaction_filter = SecretRedactionFilter()
        handler.addFilter(redaction_filter)
    if secrets:
        redaction_filter.add_secrets(secrets)

    return logger


def reset_logging(logger_name: str = DEFAULT_LOGGER_NAME) -> None:
    """Remove ALEX-owned handlers from ``logger_name`` (useful for tests)."""
    logger = logging.getLogger(logger_name)
    for handler in list(logger.handlers):
        if getattr(handler, "_alex_owned_handler", False):
            logger.removeHandler(handler)
            handler.close()
