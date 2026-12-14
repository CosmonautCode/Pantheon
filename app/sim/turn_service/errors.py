"""Errors of the turn domain."""

from __future__ import annotations

__all__ = ["NotYourTurn"]


class NotYourTurn(ValueError):
    """The user tried to act while no turn of theirs is open (plan 27)."""
