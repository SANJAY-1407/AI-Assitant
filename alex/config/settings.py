"""Centralized application configuration for ALEX.

Settings are loaded from environment variables with optional support for a
project-root ``.env`` file. Loading configuration performs validation only: it
does not import Kivy/FastAPI, connect to external services, or start the app.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Any, Literal

from pydantic import Field, SecretStr, ValidationError, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from alex.core.exceptions import InvalidConfigurationError

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_ENV_FILE = PROJECT_ROOT / ".env"

AppEnvironment = Literal["development", "production"]
LogLevel = Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]


class Settings(BaseSettings):
    """Validated ALEX application settings.

    Resolution order is explicit keyword arguments, environment variables,
    the optional project-root ``.env`` file, and then safe defaults. Sensitive
    values use :class:`~pydantic.SecretStr` and remain masked in representations
    and JSON serialization.
    """

    model_config = SettingsConfigDict(
        env_file=DEFAULT_ENV_FILE,
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_name: str = Field(
        default="ALEX - AI Personal Life Control System",
        min_length=1,
        max_length=120,
        description="Human-readable application name.",
    )
    app_version: str = Field(
        default="0.1.0",
        pattern=r"^\d+\.\d+\.\d+(?:[-+][0-9A-Za-z.-]+)?$",
        description="Application semantic version.",
    )
    app_env: AppEnvironment = Field(
        default="development",
        description="Application mode: development or production.",
    )
    log_level: LogLevel = Field(
        default="INFO",
        description="Logging level for the ALEX logger.",
    )
    backend_host: str = Field(
        default="127.0.0.1",
        min_length=1,
        max_length=255,
        description="Bind host for the local FastAPI backend.",
    )
    backend_port: int = Field(
        default=8000,
        ge=1,
        le=65535,
        description="Bind port for the local FastAPI backend.",
    )
    database_path: Path = Field(
        default=Path("alex.db"),
        description="Filesystem path for the local SQLite database file.",
    )
    ai_provider: str = Field(
        default="unconfigured",
        min_length=1,
        max_length=64,
        description="Cloud AI provider identifier placeholder.",
    )
    ai_model: str | None = Field(
        default=None,
        max_length=128,
        description="Cloud AI model identifier placeholder.",
    )
    ai_api_key: SecretStr | None = Field(
        default=None,
        description="Cloud AI API key placeholder; masked when displayed.",
    )

    @field_validator("app_name", "app_version", "backend_host", "ai_provider", mode="before")
    @classmethod
    def _strip_required_text(cls, value: Any) -> Any:
        if isinstance(value, str):
            return value.strip()
        return value

    @field_validator("backend_port", mode="before")
    @classmethod
    def _reject_boolean_port(cls, value: Any) -> Any:
        if isinstance(value, bool):
            raise ValueError("backend_port must be an integer, not a boolean")
        return value

    @field_validator("backend_host")
    @classmethod
    def _reject_whitespace_in_host(cls, value: str) -> str:
        if any(character.isspace() for character in value):
            raise ValueError("backend_host must not contain whitespace")
        return value

    @field_validator("app_env", mode="before")
    @classmethod
    def _normalize_app_env(cls, value: Any) -> Any:
        if isinstance(value, str):
            return value.strip().lower()
        return value

    @field_validator("log_level", mode="before")
    @classmethod
    def _normalize_log_level(cls, value: Any) -> Any:
        if isinstance(value, str):
            return value.strip().upper()
        return value

    @field_validator("ai_model", "ai_api_key", mode="before")
    @classmethod
    def _empty_optional_text_to_none(cls, value: Any) -> Any:
        if isinstance(value, str):
            stripped = value.strip()
            return stripped or None
        return value

    @field_validator("database_path", mode="before")
    @classmethod
    def _normalize_database_path(cls, value: Any) -> Any:
        if isinstance(value, str):
            stripped = value.strip()
            if not stripped:
                raise ValueError("database_path must not be empty")
            return Path(stripped)
        if isinstance(value, Path):
            if not str(value).strip():
                raise ValueError("database_path must not be empty")
            return value
        return value


def _format_validation_errors(exc: ValidationError) -> str:
    """Build a safe validation summary without echoing invalid input values."""
    details = []
    for error in exc.errors(include_input=False, include_url=False):
        location = ".".join(str(part) for part in error["loc"]) or "settings"
        details.append(f"{location}: {error['msg']}")
    return "; ".join(details)


def load_settings(**kwargs: Any) -> Settings:
    """Load and validate settings, translating validation errors safely.

    Args:
        **kwargs: Optional overrides passed to :class:`Settings`, such as
            ``_env_file=None`` to disable ``.env`` loading in tests.

    Raises:
        InvalidConfigurationError: If configuration values fail validation.
    """
    try:
        return Settings(**kwargs)
    except ValidationError as exc:
        raise InvalidConfigurationError(
            f"Invalid ALEX configuration: {_format_validation_errors(exc)}"
        ) from exc


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return the cached, centrally loaded application settings."""
    return load_settings()


def reset_settings_cache() -> None:
    """Clear the cached settings instance, primarily for isolated tests."""
    get_settings.cache_clear()
