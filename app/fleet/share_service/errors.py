"""The share domain's error."""

from __future__ import annotations

__all__ = ["ShareError"]


class ShareError(ValueError):
    """The file is not a Pantheon share, or not one that can be opened."""
