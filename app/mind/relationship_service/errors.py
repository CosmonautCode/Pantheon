"""Typed errors for the relationship domain."""

from __future__ import annotations

__all__ = ["SentimentUnavailable"]


class SentimentUnavailable(RuntimeError):
    """The local sentiment model cannot be loaded."""
