"""Input and output of one model run, and the provider state."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from typing import Any

from pydantic import BaseModel, ConfigDict

__all__ = ["DeltaCallback", "GenerationRequest", "GenerationResult", "ModelState", "Sampling"]

DeltaCallback = Callable[[str, str], Awaitable[None]]
"""Receives ``("reasoning" | "text", delta)`` while a run streams."""


class Sampling(BaseModel):
    model_config = ConfigDict(frozen=True)

    temperature: float = 0.9
    top_p: float = 0.95
    max_tokens: int = 4096
    enable_thinking: bool = False


class GenerationRequest(BaseModel):
    """Everything the model needs for one run. ``deps`` reach the tools (a ``TurnRun``)."""

    model_config = ConfigDict(frozen=True, arbitrary_types_allowed=True)

    user_text: str
    instructions: str
    # This run's own context, sent before ``user_text`` in the same message. The stored history
    # keeps ``user_text`` alone, so a later run does not read it again. Shared text goes in
    # ``instructions``: the engine reads a shared start once and keeps it (plan 29).
    context: str | None = None
    history_json: tuple[str, ...] = ()
    sampling: Sampling = Sampling()
    deps: Any = None
    model: str | None = None  # one villager's own model (D3); None: the default
    request_limit: int | None = None  # model requests in the tool loop; None: no limit
    retry_rate_limit: bool = True  # False for background work: give the slot back at once


class GenerationResult(BaseModel):
    model_config = ConfigDict(frozen=True)

    output_text: str
    history_json: str
    prompt_tokens: int | None = None
    completion_tokens: int | None = None
    reasoning_text: str | None = None
    first_token_ms: int | None = None
    model: str | None = None


class ModelState(BaseModel):
    """``unconfigured``, ``unknown``, ``ready``, ``auth_failed``, ``model_missing``,
    ``rate_limited`` or ``unreachable``."""

    model_config = ConfigDict(frozen=True)

    state: str
    model: str
    detail: str | None = None
    checked_at: int | None = None
