"""The provider's live log, for the Live logs section of Insights > System.

Rate-limit waits, back-offs and HTTP 429 key failovers go here, not to the Viewer's status
line. Each line is also sent live as a ``system.log`` message.

Module-level state: the last ``KEEP`` lines since the process started.
"""

from __future__ import annotations

import time
from collections import deque
from typing import Any

from app.foundation.events_service import get_event_hub

__all__ = ["KEEP", "add", "recent", "reset"]

KEEP = 200
_lines: deque[dict[str, Any]] = deque(maxlen=KEEP)


def add(kind: str, text: str) -> None:
    """One line. ``kind``: ``backoff``, ``rate_limit`` or ``http_429``."""
    line = {"at_ms": int(time.time() * 1000), "kind": kind, "text": text}
    _lines.append(line)
    get_event_hub().publish("system.log", **line)


def recent(limit: int = KEEP) -> list[dict[str, Any]]:
    """The newest lines first."""
    return list(reversed(_lines))[:limit]


def reset() -> None:
    _lines.clear()
