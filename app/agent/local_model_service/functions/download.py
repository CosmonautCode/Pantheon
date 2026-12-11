"""Download one model file at a time: resume, pause and a SHA-256 check (plan 28, D3).

The file is written as ``<name>.part`` and renamed only after its SHA-256 matches. A paused or
cut download resumes with an HTTP Range request. Nothing starts without the user's press.

Module-level state: the state of each download and the running task.
"""

from __future__ import annotations

import asyncio
import hashlib
import logging
from collections.abc import Awaitable, Callable
from pathlib import Path
from typing import Any

import httpx

from app.agent.local_model_service.errors import DownloadFailed

__all__ = ["CHUNK", "cancel", "make_client", "pause", "reset", "start", "states"]

logger = logging.getLogger(__name__)
CHUNK = 1024 * 1024
_states: dict[str, dict[str, Any]] = {}
_tasks: dict[str, asyncio.Task] = {}


def make_client() -> httpx.AsyncClient:
    """The HTTP client (tests patch this at the I/O boundary)."""
    return httpx.AsyncClient(follow_redirects=True, timeout=httpx.Timeout(30.0, read=120.0))


def reset() -> None:
    for task in _tasks.values():
        task.cancel()
    _tasks.clear()
    _states.clear()


def states() -> dict[str, dict[str, Any]]:
    return {k: dict(v) for k, v in _states.items()}


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(CHUNK), b""):
            digest.update(block)
    return digest.hexdigest()


async def _fetch(model_id: str, url: str, part: Path) -> None:
    state = _states[model_id]
    have = part.stat().st_size if part.exists() else 0
    headers = {"Range": f"bytes={have}-"} if have else {}
    async with make_client() as client, client.stream("GET", url, headers=headers) as reply:
        if reply.status_code == 416:  # the part file is already whole
            return
        if reply.status_code not in (200, 206):
            raise DownloadFailed(f"HTTP {reply.status_code} from the download link")
        if reply.status_code == 200:
            have = 0  # the server ignored the Range: start again
        size = reply.headers.get("content-length")
        if size is not None:
            state["total"] = have + int(size)
        state["got"] = have
        with part.open("ab" if have else "wb") as out:
            async for chunk in reply.aiter_bytes(CHUNK):
                out.write(chunk)
                state["got"] += len(chunk)


async def _run(model_id: str, url: str, target: Path, sha256: str | None,
               on_done: Callable[[Path], Awaitable[None] | None]) -> None:  # fmt: skip
    state = _states[model_id]
    part = target.with_name(target.name + ".part")
    try:
        await _fetch(model_id, url, part)
        if sha256:
            state["state"] = "checking"
            found = await asyncio.to_thread(_sha256, part)
            if found.lower() != sha256.lower():
                part.unlink(missing_ok=True)
                raise DownloadFailed("the file did not match its SHA-256; it was deleted")
        part.replace(target)
        state["state"] = "done"
        result = on_done(target)
        if asyncio.iscoroutine(result):
            await result
    except asyncio.CancelledError:
        if state["state"] != "cancelled":
            state["state"] = "paused"
        raise
    except (DownloadFailed, httpx.HTTPError, OSError) as err:
        state.update(state="failed", error=str(err))
        logger.warning("Download of %s failed: %s", model_id, err)
    finally:
        _tasks.pop(model_id, None)


def start(model_id: str, url: str, target: Path, *, size: int | None, sha256: str | None,
          on_done: Callable[[Path], Awaitable[None] | None]) -> dict[str, Any]:  # fmt: skip
    """Start or resume. One download at a time: a second start while one runs is refused."""
    running = [k for k in _tasks if k != model_id]
    if running:
        raise DownloadFailed(f"{running[0]} is downloading: pause it first")
    if model_id in _tasks:
        return dict(_states[model_id])
    part = target.with_name(target.name + ".part")
    _states[model_id] = {"state": "downloading", "got": part.stat().st_size if part.exists()
                         else 0, "total": size, "error": None}  # fmt: skip
    _tasks[model_id] = asyncio.get_running_loop().create_task(
        _run(model_id, url, target, sha256, on_done)
    )
    return dict(_states[model_id])


def pause(model_id: str) -> None:
    task = _tasks.get(model_id)
    if task is not None:
        task.cancel()
    if model_id in _states and _states[model_id]["state"] == "downloading":
        _states[model_id]["state"] = "paused"


async def cancel(model_id: str, target: Path) -> None:
    """Stop, wait for the file to close, and delete the part file."""
    if model_id in _states:
        _states[model_id]["state"] = "cancelled"
    task = _tasks.get(model_id)
    if task is not None:
        task.cancel()
        await asyncio.gather(task, return_exceptions=True)
    target.with_name(target.name + ".part").unlink(missing_ok=True)
    _states.pop(model_id, None)
