"""Per-key request limits, 429 cooldowns, and shared request concurrency."""

from __future__ import annotations

import asyncio
import time
from collections.abc import AsyncIterator, Iterator
from contextlib import asynccontextmanager, contextmanager
from contextvars import ContextVar, Token
from dataclasses import dataclass
from typing import Any

from app.agent.llm_service.functions import provider_log, stats
from app.foundation.events_service import get_event_hub

__all__ = [
    "backoff",
    "configure",
    "cooldown_left",
    "current_key_index",
    "current_priority",
    "failover_on_429",
    "MAX_RETRY_WAIT_SECONDS",
    "next_turn_key",
    "priority_context",
    "recovered",
    "reset",
    "slot",
    "usage",
]


@dataclass
class _KeyBucket:
    tokens: float
    refilled_at: float
    cooldown_until: float = 0.0
    strikes: int = 0


@dataclass
class _TurnKeySelection:
    key_index: int
    tried: set[int]


_capacity = 4
_rpm = 20
_semaphore: asyncio.Semaphore | None = None
_in_use = 0
_waiting_turns = 0
_buckets = [_KeyBucket(1.0, time.monotonic())]
_next_turn_key = 0
MAX_RETRY_WAIT_SECONDS = 60.0
_first_pause = 30.0
_token_cap = 1.0
_request_priority: ContextVar[bool] = ContextVar("llm_request_priority", default=False)
_turn_key_selection: ContextVar[_TurnKeySelection | None] = ContextVar(
    "llm_turn_key_selection", default=None
)


def configure(
    *,
    max_concurrency: int,
    rpm: int,
    first_pause: float = 30.0,
    max_backoff: float = 60.0,
    key_count: int = 1,
) -> None:
    global _capacity, _rpm, _semaphore, _buckets, _next_turn_key, _first_pause
    global _token_cap, MAX_RETRY_WAIT_SECONDS
    _capacity, _rpm, _first_pause = max(1, max_concurrency), max(1, rpm), max(0.0, first_pause)
    MAX_RETRY_WAIT_SECONDS = max(1.0, max_backoff)
    _token_cap = max(5.0, float(_rpm) / 6.0)
    now = time.monotonic()
    _semaphore = None
    _buckets = [_KeyBucket(1.0, now) for _ in range(max(1, key_count))]
    _next_turn_key = 0


def reset() -> None:
    configure(max_concurrency=4, rpm=20, key_count=1)


def backoff(key_index: int) -> float:
    bucket = _buckets[key_index]
    bucket.strikes += 1
    pause = min(MAX_RETRY_WAIT_SECONDS, _first_pause * 2 ** (bucket.strikes - 1))
    bucket.cooldown_until = max(bucket.cooldown_until, time.monotonic() + pause)
    return pause


def recovered(key_index: int) -> None:
    _buckets[key_index].strikes = 0


def cooldown_left(key_index: int | None = None) -> float:
    now = time.monotonic()
    if key_index is not None:
        return max(0.0, _buckets[key_index].cooldown_until - now)
    return min((max(0.0, bucket.cooldown_until - now) for bucket in _buckets), default=0.0)


@contextmanager
def priority_context(priority: bool, selection: _TurnKeySelection) -> Iterator[None]:
    priority_token: Token[bool] = _request_priority.set(priority)
    key_token: Token[_TurnKeySelection | None] = _turn_key_selection.set(selection)
    try:
        yield
    finally:
        _turn_key_selection.reset(key_token)
        _request_priority.reset(priority_token)


def current_priority() -> bool:
    return _request_priority.get()


def current_key_index() -> int:
    """The turn's key slot. A turn that began before the keys changed keeps a valid slot."""
    selection = _turn_key_selection.get()
    return selection.key_index % len(_buckets) if selection is not None else 0


def next_turn_key() -> _TurnKeySelection:
    global _next_turn_key
    key_index = _next_turn_key % len(_buckets)
    _next_turn_key = (key_index + 1) % len(_buckets)
    return _TurnKeySelection(key_index, {key_index})


def failover_on_429() -> int:
    selection = _turn_key_selection.get()
    if selection is None:
        return 0
    now = time.monotonic()
    selection.key_index %= len(_buckets)  # the keys may have changed since the turn began
    # Drop keys from `tried` once their cooldown has expired so they can be tried again.
    selection.tried = {
        k for k in selection.tried if k < len(_buckets) and _buckets[k].cooldown_until > now
    }
    candidates = [
        (selection.key_index + offset) % len(_buckets)
        for offset in range(1, len(_buckets) + 1)
        if (selection.key_index + offset) % len(_buckets) not in selection.tried
    ]
    if not candidates:
        return selection.key_index
    key_index = next(
        (candidate for candidate in candidates if _buckets[candidate].cooldown_until <= now),
        selection.key_index,  # stay on current key if no alternate is ready
    )
    selection.key_index = key_index
    selection.tried.add(key_index)
    return key_index


def _sem() -> asyncio.Semaphore:
    global _semaphore
    if _semaphore is None:
        _semaphore = asyncio.Semaphore(_capacity)
    return _semaphore


def _status(state: str, text: str, seconds: float) -> None:
    get_event_hub().publish("system.status", state=state, text=text,
                            until_ms=int((time.time() + seconds) * 1000))  # fmt: skip


def _key_label(key_index: int) -> str:
    if key_index < 26:
        return chr(ord("A") + key_index)
    return str(key_index + 1)


async def _take_token(key_index: int) -> None:
    bucket = _buckets[key_index]
    while True:
        now = time.monotonic()
        bucket.tokens = min(_token_cap, bucket.tokens + (now - bucket.refilled_at) * _rpm / 60.0)
        bucket.refilled_at = now
        token_wait = (1.0 - bucket.tokens) * 60.0 / _rpm
        cooldown_wait = max(0.0, bucket.cooldown_until - now)
        if cooldown_wait <= 0.0 and token_wait <= 0.0:
            bucket.tokens -= 1.0
            return
        pause = max(token_wait, cooldown_wait)
        wait = pause
        is_backoff = cooldown_wait > token_wait
        if wait > 1.0:
            if is_backoff:  # provider detail: Insights > System > Live logs, not the status line
                provider_log.add(
                    "backoff",
                    f"NVIDIA asked Key {_key_label(key_index)} to slow down: "
                    f"waiting {wait:.0f} s before its next request.",
                )
            else:
                _status(
                    "rate_limit",
                    f"Waiting for the model: {_rpm} requests a minute per key "
                    "are allowed and this key's are used up.",
                    wait,
                )
        stats.waited("backoff" if is_backoff else "rate", wait)
        await asyncio.sleep(wait)


@asynccontextmanager
async def slot(*, priority: bool = True, key_index: int) -> AsyncIterator[None]:
    """Reserve concurrency before pacing, so queued requests cannot burst past the limiter."""
    global _in_use, _waiting_turns
    if priority:
        _waiting_turns += 1
    waiting = priority
    try:
        while not priority and _waiting_turns > 0:
            await asyncio.sleep(0.5)
        async with _sem():
            await _take_token(key_index)
            if waiting:
                _waiting_turns -= 1
                waiting = False
            _in_use += 1
            try:
                yield
            finally:
                _in_use -= 1
    finally:
        if waiting:
            _waiting_turns -= 1


def usage() -> dict[str, Any]:
    return {
        "in_use": _in_use,
        "capacity": _capacity,
        "rpm": _rpm * len(_buckets),
        "keys": len(_buckets),
        "tokens": round(sum(bucket.tokens for bucket in _buckets), 2),
        "cooldown_s": round(cooldown_left(), 1),
        "waiting_turns": _waiting_turns,
    }
