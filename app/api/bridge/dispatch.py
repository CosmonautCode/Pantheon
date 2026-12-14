"""One call from the desktop window, sent into the app in-process (plan 33, D1 and D2).

The call goes through ``httpx.ASGITransport``: no socket, but the same routes, validation, error
handlers and status codes as a browser gets over HTTP. Only ``/api/`` paths are allowed, and a
failed route comes back as a status, never as an exception into the bridge.
"""

from __future__ import annotations

import json
import logging

import httpx

__all__ = ["BASE_URL", "STREAMS", "reply", "send"]

BASE_URL = "http://pantheon.bridge"  # httpx needs a base; no request leaves the process
STREAMS = frozenset({"/api/stream"})  # endless replies: the bridge pushes events instead (D5)


def reply(status: int, detail: str) -> dict:
    """A reply that the app did not make, in the shape of one that it did."""
    return {"status": status, "body": json.dumps({"detail": detail}), "type": "application/json"}


async def send(
    client: httpx.AsyncClient,
    method: str,
    path: str,
    body: str | None = None,
    content_type: str | None = None,
) -> dict:
    """Send ``method path`` with ``body`` to the app. Returns ``{status, body, type}``."""
    if not path.startswith("/api/") or path.split("?", 1)[0] in STREAMS:
        return reply(404, f"not available in the desktop app: {path}")
    headers = {"content-type": content_type} if content_type else {}
    try:
        answer = await client.request(method.upper(), path, content=body, headers=headers)
    except Exception as err:  # the boundary, as uvicorn: a failed route is a 500, not lost
        logging.getLogger(__name__).exception("%s %s failed", method, path)
        return reply(500, f"{type(err).__name__}: {err}")
    return {
        "status": answer.status_code,
        "body": answer.text,
        "type": answer.headers.get("content-type", ""),
    }
