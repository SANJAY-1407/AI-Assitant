"""Shared test fixtures for ALEX configuration and core tests."""

from __future__ import annotations

from collections.abc import Iterator

import pytest

from alex.config.settings import reset_settings_cache
from alex.core.logging_config import reset_logging

SETTINGS_ENV_VARS = (
    "APP_NAME",
    "APP_VERSION",
    "APP_ENV",
    "LOG_LEVEL",
    "BACKEND_HOST",
    "BACKEND_PORT",
    "DATABASE_PATH",
    "AI_PROVIDER",
    "AI_MODEL",
    "AI_API_KEY",
)


@pytest.fixture(autouse=True)
def isolated_alex_environment(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """Clear settings-related env vars and caches around every test."""
    for variable in SETTINGS_ENV_VARS:
        monkeypatch.delenv(variable, raising=False)
    reset_settings_cache()
    reset_logging()
    yield
    reset_settings_cache()
    reset_logging()
