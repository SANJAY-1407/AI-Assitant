"""Tests for the ALEX custom exception hierarchy."""

from __future__ import annotations

from alex.core.exceptions import (
    AlexError,
    ConfigurationError,
    InvalidConfigurationError,
)


def test_exception_hierarchy() -> None:
    assert issubclass(AlexError, Exception)
    assert issubclass(ConfigurationError, AlexError)
    assert issubclass(InvalidConfigurationError, ConfigurationError)


def test_base_exception_stores_message() -> None:
    error = AlexError("Something went wrong.")

    assert error.message == "Something went wrong."
    assert str(error) == "Something went wrong."


def test_base_exception_has_default_message() -> None:
    error = AlexError()

    assert str(error) == "An ALEX error occurred."


def test_configuration_exceptions_can_be_caught_as_base() -> None:
    try:
        raise InvalidConfigurationError("Bad value.")
    except AlexError as error:
        assert isinstance(error, ConfigurationError)
        assert isinstance(error, InvalidConfigurationError)
        assert str(error) == "Bad value."
    else:
        raise AssertionError("Expected InvalidConfigurationError to be raised.")
