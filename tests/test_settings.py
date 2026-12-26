"""Tests for centralized ALEX settings loading and validation."""

from __future__ import annotations

from pathlib import Path

import pytest

from alex.config.settings import (
    DEFAULT_ENV_FILE,
    PROJECT_ROOT,
    Settings,
    get_settings,
    load_settings,
    reset_settings_cache,
)
from alex.core.exceptions import ConfigurationError, InvalidConfigurationError


def test_default_settings(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("APP_NAME", raising=False)
    monkeypatch.delenv("APP_VERSION", raising=False)

    settings = load_settings(_env_file=None)

    assert settings.app_name == "ALEX - AI Personal Life Control System"
    assert settings.app_version == "0.1.0"
    assert settings.app_env == "development"
    assert settings.log_level == "INFO"
    assert settings.backend_host == "127.0.0.1"
    assert settings.backend_port == 8000
    assert settings.database_path == Path("alex.db")
    assert settings.ai_provider == "unconfigured"
    assert settings.ai_model is None
    assert settings.ai_api_key is None


def test_project_root_and_optional_env_file_locations() -> None:
    assert PROJECT_ROOT == Path(__file__).resolve().parents[1]
    assert DEFAULT_ENV_FILE == PROJECT_ROOT / ".env"
    assert DEFAULT_ENV_FILE.exists() is False


def test_environment_variable_overrides(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("APP_NAME", "  ALEX Test Instance  ")
    monkeypatch.setenv("APP_VERSION", "1.2.3")
    monkeypatch.setenv("APP_ENV", "PRODUCTION")
    monkeypatch.setenv("LOG_LEVEL", "debug")
    monkeypatch.setenv("BACKEND_HOST", "localhost")
    monkeypatch.setenv("BACKEND_PORT", "9090")
    monkeypatch.setenv("DATABASE_PATH", "./data/alex-test.db")
    monkeypatch.setenv("AI_PROVIDER", "example-provider")
    monkeypatch.setenv("AI_MODEL", "example-model")
    monkeypatch.setenv("AI_API_KEY", "unit-test-only-placeholder-key-123456")

    settings = load_settings(_env_file=None)

    assert settings.app_name == "ALEX Test Instance"
    assert settings.app_version == "1.2.3"
    assert settings.app_env == "production"
    assert settings.log_level == "DEBUG"
    assert settings.backend_host == "localhost"
    assert settings.backend_port == 9090
    assert settings.database_path == Path("data/alex-test.db")
    assert settings.ai_provider == "example-provider"
    assert settings.ai_model == "example-model"
    assert settings.ai_api_key is not None
    assert settings.ai_api_key.get_secret_value() == "unit-test-only-placeholder-key-123456"


def test_optional_dotenv_loading_without_creating_real_env(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    dotenv_file = tmp_path / ".env.test"
    dotenv_file.write_text(
        "APP_ENV=production\n"
        "LOG_LEVEL=warning\n"
        "BACKEND_PORT=8123\n"
        "AI_MODEL=dotenv-model\n"
        "AI_API_KEY=unit-test-dotenv-placeholder-only-123456\n",
        encoding="utf-8",
    )
    monkeypatch.setenv("BACKEND_HOST", "env-host")

    settings = load_settings(_env_file=dotenv_file)

    assert settings.app_env == "production"
    assert settings.log_level == "WARNING"
    assert settings.backend_port == 8123
    assert settings.backend_host == "env-host"
    assert settings.ai_model == "dotenv-model"
    assert settings.ai_api_key is not None
    assert settings.ai_api_key.get_secret_value() == "unit-test-dotenv-placeholder-only-123456"
    assert not (PROJECT_ROOT / ".env").exists()


def test_explicit_arguments_override_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("BACKEND_PORT", "9000")
    monkeypatch.setenv("APP_ENV", "production")

    settings = load_settings(
        _env_file=None,
        backend_port=8100,
        app_env="development",
    )

    assert settings.backend_port == 8100
    assert settings.app_env == "development"


def test_empty_optional_ai_values_become_none(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("AI_MODEL", "   ")
    monkeypatch.setenv("AI_API_KEY", "")

    settings = load_settings(_env_file=None)

    assert settings.ai_model is None
    assert settings.ai_api_key is None


@pytest.mark.parametrize(
    ("variable", "value", "expected_field"),
    [
        ("APP_ENV", "staging", "app_env"),
        ("LOG_LEVEL", "VERBOSE", "log_level"),
        ("BACKEND_PORT", "0", "backend_port"),
        ("BACKEND_PORT", "70000", "backend_port"),
        ("BACKEND_PORT", "not-a-port", "backend_port"),
        ("BACKEND_HOST", "127.0.0.1 bad", "backend_host"),
        ("DATABASE_PATH", "   ", "database_path"),
        ("APP_NAME", "   ", "app_name"),
        ("APP_VERSION", "not-a-version", "app_version"),
    ],
)
def test_invalid_environment_values_raise_safe_configuration_error(
    monkeypatch: pytest.MonkeyPatch,
    variable: str,
    value: str,
    expected_field: str,
) -> None:
    monkeypatch.setenv(variable, value)

    with pytest.raises(InvalidConfigurationError) as exc_info:
        load_settings(_env_file=None)

    message = str(exc_info.value)
    assert expected_field in message
    if value.strip():
        assert value not in message
    assert isinstance(exc_info.value, ConfigurationError)


def test_boolean_backend_port_is_rejected() -> None:
    with pytest.raises(InvalidConfigurationError) as exc_info:
        load_settings(_env_file=None, backend_port=True)

    assert "backend_port" in str(exc_info.value)


def test_secret_values_are_masked_in_representations(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    secret = "unit-test-secret-value-that-must-not-leak-123456"
    monkeypatch.setenv("AI_API_KEY", secret)

    settings = load_settings(_env_file=None)

    assert settings.ai_api_key is not None
    assert settings.ai_api_key.get_secret_value() == secret
    assert secret not in repr(settings)
    assert secret not in str(settings)
    assert secret not in settings.model_dump_json()
    assert str(settings.ai_api_key) == "**********"


def test_get_settings_is_cached_and_cache_can_be_reset(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("APP_ENV", "production")

    first = get_settings()
    second = get_settings()

    assert first is second
    assert first.app_env == "production"

    reset_settings_cache()
    monkeypatch.setenv("APP_ENV", "development")
    third = get_settings()

    assert third is not first
    assert third.app_env == "development"


def test_settings_model_can_be_instantiated_directly() -> None:
    settings = Settings(_env_file=None, backend_port=8200)

    assert isinstance(settings, Settings)
    assert settings.backend_port == 8200
