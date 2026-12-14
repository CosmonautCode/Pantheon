"""The live events for the desktop window (plan 33, D5): what ``/api/stream`` sends a browser.

The pump reads the event hub and sends what came in, as one JSON list, at most once each
``BATCH_S``. A busy turn makes many events, and one call into the window for each could hold up
the page.
"""

from __future__ import annotations

import asyncio
import contextlib
import json
from collections.abc import Callable

from app.foundation.events_service import get_event_hub

__all__ = ["BATCH_S", "pump"]

BATCH_S = 0.1


async def pump(send: Callable[[str], object], interval: float = BATCH_S) -> None:
    """Send the hub's events to ``send`` in batches until cancelled. ``send`` may block (it
    waits for the window), so it runs in a worker thread."""
    batch: list[dict] = []

    async def collect() -> None:
        async for message in get_event_hub().subscribe():
            batch.append(message)

    reader = asyncio.create_task(collect())
    try:
        while True:
            await asyncio.sleep(interval)
            if batch:
                text = json.dumps(batch, default=str)
                batch.clear()
                await asyncio.to_thread(send, text)
    finally:
        reader.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await reader
