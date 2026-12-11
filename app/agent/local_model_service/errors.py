"""Typed errors of the local model domain (plan 28)."""

from __future__ import annotations

__all__ = [
    "DownloadFailed",
    "EngineFailed",
    "EngineNotFound",
    "LocalModelError",
    "ModelNotInstalled",
]


class LocalModelError(Exception):
    """Base error of the local model domain."""


class ModelNotInstalled(LocalModelError):
    """No installed model has that id, or its file is gone."""


class DownloadFailed(LocalModelError):
    """A download stopped, or its file did not match the expected SHA-256."""


class EngineNotFound(LocalModelError):
    """``llama-server`` is not bundled and not on the PATH."""


class EngineFailed(LocalModelError):
    """``llama-server`` exited, or did not become healthy in time."""
