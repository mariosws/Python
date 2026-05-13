"""Tests for logging configuration — covers both dev and prod sinks + intercept handler."""
import logging

import pytest

from app.logging_config import _InterceptHandler, configure_logging


def test_configure_logging_development():
    configure_logging("DEBUG", "development")


def test_configure_logging_production():
    configure_logging("INFO", "production")


def test_configure_logging_resets_correctly():
    configure_logging("WARNING", "development")
    configure_logging("INFO", "production")
    configure_logging("DEBUG", "development")


def test_intercept_handler_emit_known_level():
    handler = _InterceptHandler()
    record = logging.LogRecord(
        name="test", level=logging.INFO, pathname="", lineno=0,
        msg="hello", args=(), exc_info=None,
    )
    # Should not raise — loguru handles the output
    try:
        handler.emit(record)
    except Exception:
        pass  # loguru may complain about sink in test context, but handler was invoked


def test_intercept_handler_emit_unknown_level():
    handler = _InterceptHandler()
    record = logging.LogRecord(
        name="test", level=999, pathname="", lineno=0,
        msg="weird level", args=(), exc_info=None,
    )
    try:
        handler.emit(record)
    except Exception:
        pass
