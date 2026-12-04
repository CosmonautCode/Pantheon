"""Fan-out of live world events to Viewer streams (SSE).

Module-level state: one queue per subscriber. ``publish`` never blocks: a slow subscriber
whose queue is full loses the oldest event, not the world's time.
"""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator
from typing import Any

__all__ = ["QUEUE_SIZE", "publish", "reset", "subscribe", "subscriber_count"]

QUEUE_SIZE = 500
_subscribers: set[asyncio.Queue[dict[str, Any]]] = set()


def publish(topic: str, **data: Any) -> None:
    message = {"type": topic, **data}
    for queue in list(_subscribers):
        if queue.full():
            queue.get_nowait()
        queue.put_nowait(message)


async def subscribe() -> AsyncIterator[dict[str, Any]]:
    queue: asyncio.Queue[dict[str, Any]] = asyncio.Queue(QUEUE_SIZE)
    _subscribers.add(queue)
    try:
        while True:
            yield await queue.get()
    finally:
        _subscribers.discard(queue)


def subscriber_count() -> int:
    return len(_subscribers)


def reset() -> None:
    _subscribers.clear()
