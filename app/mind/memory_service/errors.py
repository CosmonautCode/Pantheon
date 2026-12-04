"""Typed errors for the memory domain."""

from __future__ import annotations

__all__ = ["MemoryStoreNotConfigured"]


class MemoryStoreNotConfigured(RuntimeError):
    """No memory store file is set for the current agent."""
