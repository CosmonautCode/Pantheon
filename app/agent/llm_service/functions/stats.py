"""Counters about the model provider, for the System analytics page and the status line.

Module-level state: totals since the process started, and the last 300 call durations.
"""

from __future__ import annotations

import time
from collections import Counter, deque
from typing import Any

from app.foundation.common_service import mathstats

__all__ = ["call_finished", "call_started", "reset", "snapshot", "waited"]

_totals: Counter[str] = Counter()
_errors: Counter[str] = Counter()
_durations: deque[float] = deque(maxlen=300)
_wait = {"rate": 0.0, "backoff": 0.0}
_started = time.time()
_last_error: str | None = None


def reset() -> None:
    global _started, _last_error
    _totals.clear()
    _errors.clear()
    _durations.clear()
    _wait.update(rate=0.0, backoff=0.0)
    _started, _last_error = time.time(), None


def call_started() -> float:
    _totals["calls"] += 1
    return time.monotonic()


def call_finished(started: float, error: str | None = None, tokens: int | None = None) -> None:
    global _last_error
    _durations.append(time.monotonic() - started)
    if error:
        _errors[error] += 1
        _last_error = error
    else:
        _totals["ok"] += 1
    if tokens:
        _totals["tokens"] += tokens


def waited(kind: str, seconds: float) -> None:
    _wait[kind] = _wait.get(kind, 0.0) + seconds


def snapshot() -> dict[str, Any]:
    calls = _totals["calls"]
    return {
        "since": _started,
        "calls": calls,
        "ok": _totals["ok"],
        "errors": dict(_errors),
        "error_rate": round(sum(_errors.values()) / calls, 3) if calls else None,
        "rate_limited": _errors.get("LlmRateLimitedError", 0),
        "last_error": _last_error,
        "tokens": _totals["tokens"],
        "call_seconds": mathstats.summary(_durations),
        "waited_rate_s": round(_wait["rate"], 1),
        "waited_backoff_s": round(_wait["backoff"], 1),
    }
