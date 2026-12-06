"""Client-side limits for the hosted endpoint: concurrent calls and requests per minute.

Copied from HyenaBot. Module-level state: a semaphore, a token bucket and a cool-down. Callers
wait for a slot; they are never rejected. After a 429, ``backoff`` pauses every new request:
5 s, then 10, 20, 40, at most 60, until a request succeeds again (``recovered``).
Turns ask with ``priority=True``; background jobs (diary, reviews) wait while a turn waits.
"""

from __future__ import annotations

import asyncio
import time
from collections.abc import AsyncIterator, Iterator
from contextlib import asynccontextmanager, contextmanager
from contextvars import ContextVar, Token
from typing import Any

from app.agent.llm_service.functions import stats
from app.foundation.events_service import get_event_hub

__all__ = [
    "backoff",
    "configure",
    "cooldown_left",
    "current_priority",
    "priority_context",
    "recovered",
    "reset",
    "slot",
    "usage",
]

_capacity = 4
_rpm = 20
_semaphore: asyncio.Semaphore | None = None
_tokens = 1.0
_refilled_at = 0.0
_in_use = 0
_waiting_turns = 0
_cooldown_until = 0.0
_strikes = 0
_first_pause, _MAX_PAUSE = 5.0, 60.0
_request_priority: ContextVar[bool] = ContextVar("llm_request_priority", default=False)


def configure(*, max_concurrency: int, rpm: int, first_pause: float = 5.0) -> None:
    global _capacity, _rpm, _semaphore, _tokens, _refilled_at, _cooldown_until, _strikes
    global _first_pause
    _capacity, _rpm, _first_pause = max(1, max_concurrency), max(1, rpm), max(0.0, first_pause)
    _semaphore, _tokens, _refilled_at = None, 1.0, time.monotonic()
    _cooldown_until, _strikes = 0.0, 0


def reset() -> None:
    configure(max_concurrency=4, rpm=20)


def backoff() -> float:
    global _cooldown_until, _strikes
    _strikes += 1
    pause = min(_MAX_PAUSE, _first_pause * 2 ** (_strikes - 1))
    _cooldown_until = max(_cooldown_until, time.monotonic() + pause)
    return pause


def recovered() -> None:
    global _strikes
    _strikes = 0


def cooldown_left() -> float:
    return max(0.0, _cooldown_until - time.monotonic())


@contextmanager
def priority_context(priority: bool) -> Iterator[None]:
    token: Token[bool] = _request_priority.set(priority)
    try:
        yield
    finally:
        _request_priority.reset(token)


def current_priority() -> bool:
    return _request_priority.get()


def _sem() -> asyncio.Semaphore:
    global _semaphore
    if _semaphore is None:
        _semaphore = asyncio.Semaphore(_capacity)
    return _semaphore


def _status(state: str, text: str, seconds: float) -> None:
    get_event_hub().publish("system.status", state=state, text=text,
                            until_ms=int((time.time() + seconds) * 1000))  # fmt: skip


async def _take_token() -> None:
    global _tokens, _refilled_at
    while True:
        now = time.monotonic()
        _tokens = min(1.0, _tokens + (now - _refilled_at) * _rpm / 60.0)
        _refilled_at = now
        if _tokens >= 1.0:
            _tokens -= 1.0
            return
        pause = (1.0 - _tokens) * 60.0 / _rpm
        if pause > 1.0:
            _status("rate_limit", f"Waiting for the model: {_rpm} requests a minute are allowed "
                    "and this minute's are used up.", pause)  # fmt: skip
        stats.waited("rate", pause)
        await asyncio.sleep(pause)


@asynccontextmanager
async def slot(*, priority: bool = True) -> AsyncIterator[None]:
    """Wait for a request token and hold a slot while its HTTP request is sent."""
    global _in_use, _waiting_turns
    if priority:
        _waiting_turns += 1
    try:
        while not priority and _waiting_turns > 0:
            await asyncio.sleep(0.5)
        while (left := cooldown_left()) > 0:
            _status("backoff", "The model provider asked us to slow down (HTTP 429). "
                    "Every call pauses until the back-off ends.", left)  # fmt: skip
            stats.waited("backoff", left)
            await asyncio.sleep(left)
        await _take_token()
    finally:
        if priority:
            _waiting_turns -= 1
    async with _sem():
        _in_use += 1
        try:
            yield
        finally:
            _in_use -= 1


def usage() -> dict[str, Any]:
    return {
        "in_use": _in_use,
        "capacity": _capacity,
        "rpm": _rpm,
        "tokens": round(_tokens, 2),
        "cooldown_s": round(cooldown_left(), 1),
        "waiting_turns": _waiting_turns,
    }
