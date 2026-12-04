"""Live thinking for the Viewer: the model's streamed text, sent in small batches.

One ``Streamer`` per turn. Deltas are joined and published every half second (or every 300
characters), so the stream stays light even for a fast model.
"""

from __future__ import annotations

import time

from app.foundation.events_service import get_event_hub

__all__ = ["Streamer"]

_EVERY_S, _EVERY_CHARS = 0.5, 300


class Streamer:
    def __init__(self, slug: str, turn_id: int):
        self.slug, self.turn_id = slug, turn_id
        self._parts: dict[str, list[str]] = {"text": [], "reasoning": []}
        self._sent_at = time.monotonic()

    async def __call__(self, kind: str, delta: str) -> None:
        self._parts.setdefault(kind, []).append(delta)
        size = sum(len(p) for parts in self._parts.values() for p in parts)
        if size >= _EVERY_CHARS or time.monotonic() - self._sent_at >= _EVERY_S:
            self.flush()

    def flush(self) -> None:
        hub = get_event_hub()
        for kind, parts in self._parts.items():
            if parts:
                hub.publish("turn.delta", agent=self.slug, turn_id=self.turn_id, kind=kind,
                            text="".join(parts))  # fmt: skip
                parts.clear()
        self._sent_at = time.monotonic()
