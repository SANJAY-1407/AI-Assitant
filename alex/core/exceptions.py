"""Custom exception hierarchy for ALEX.

This module contains shared application and configuration exceptions only.
Feature-specific business exceptions will be added alongside those features.
"""

from __future__ import annotations


class AlexError(Exception):
    """Base class for all ALEX-specific exceptions."""

    def __init__(self, message: str = "An ALEX error occurred.") -> None:
        self.message = message
        super().__init__(message)


class ConfigurationError(AlexError):
    """Base class for configuration-related errors."""


class InvalidConfigurationError(ConfigurationError):
    """Raised when application configuration is invalid or cannot be loaded."""
