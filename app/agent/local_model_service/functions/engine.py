"""The local engine: ``llama-server`` as a child process on a free local port (plan 28, D1).

A failed start, or a crash soon after a start, moves down a ladder and tries again: 0 the
planned placement, 1 processor only, 2 processor only without the quantised KV cache. A crash
after ``STEADY_SECONDS`` of service starts the same rung again (plan 30). A user's Stop ends it.

Module-level state: the process, its tasks, its state and the listeners told of each change.
"""

from __future__ import annotations

import asyncio
import os
import shutil
import socket
import subprocess
import sys
import time
from collections import deque
from collections.abc import Callable
from pathlib import Path
from typing import Any

import httpx

from app.agent.local_model_service.errors import EngineFailed, EngineNotFound
from app.agent.local_model_service.functions import child_guard, engine_args, engine_fetch

__all__ = ["HEALTH_TIMEOUT", "STEADY_SECONDS", "clear_failure", "ensure", "find_binary", "healthy",
           "lines", "make_process", "on_change", "reset", "start", "state", "stop"]  # fmt: skip

HEALTH_TIMEOUT = 240.0
STEADY_SECONDS = 120  # a crash after this long is not the placement's fault
LAST_RUNG = engine_args.LAST_RUNG
_NAMES = ("llama-server.exe", "llama-server")
_KEEP = ("error", "failed", "loaded", "listening", "out of memory", "unable")
_state: dict[str, Any] = {"state": "stopped", "model": None, "url": None, "error": None,
                          "rung": 0, "context": None, "flags": {}, "started_at": None}  # fmt: skip
_proc: list[Any] = [None]
_gen = [0]  # each start or Stop takes a new number: an older start that loses its engine quits
_tasks: dict[str, asyncio.Task] = {}
_listeners: list[Callable[[dict[str, Any], str | None], None]] = []
_lines: deque[str] = deque(maxlen=60)


async def make_process(*args: str) -> Any:
    """Start the child and tie it to the app's life (tests patch this at the I/O boundary)."""
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    proc = await asyncio.create_subprocess_exec(
        *args, stdout=asyncio.subprocess.DEVNULL, stderr=asyncio.subprocess.PIPE,
        creationflags=flags,
    )  # fmt: skip
    child_guard.bind(proc.pid)
    return proc


async def healthy(url: str) -> bool:
    """True when ``/health`` answers 200 (tests patch this)."""
    try:
        async with httpx.AsyncClient(timeout=3.0) as client:
            return (await client.get(f"{url}/health")).status_code == 200
    except httpx.HTTPError:
        return False


def find_binary() -> Path | None:
    """The engine to run: a set path, the downloaded pack for this hardware, the bundled one,
    then any other downloaded pack, then the PATH."""
    roots = [os.environ.get("PANTHEON_LLAMA_SERVER", "")]
    fetched = engine_fetch.installed()  # from the AI page, the pack for this hardware first
    if fetched and fetched[0] == engine_fetch.preferred():
        roots.append(str(engine_fetch.pack_folder(fetched[0])))
    bundle = getattr(sys, "_MEIPASS", None)
    if bundle:
        roots.append(str(Path(bundle) / "llama"))
    roots.append(str(Path(__file__).resolve().parents[4] / "vendor" / "llama"))
    for pack in fetched:
        roots += [str(engine_fetch.pack_folder(pack)), str(engine_fetch.folder())]
    for root in filter(None, roots):
        path = Path(root)
        if path.is_file():
            return path
        for name in _NAMES:
            if (path / name).is_file():
                return path / name
    found = shutil.which("llama-server")
    return Path(found) if found else None


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def on_change(listener: Callable[[dict[str, Any], str | None], None]) -> None:
    """``listener(state, log_line)``: called on each change, and for each kept log line."""
    if listener not in _listeners:
        _listeners.append(listener)


def _tell(line: str | None = None, **changes: Any) -> None:
    _state.update(changes)
    for listener in list(_listeners):
        listener(dict(_state), line)


def state() -> dict[str, Any]:
    return dict(_state)


def lines() -> list[str]:
    return list(_lines)


async def _read(stream: asyncio.StreamReader) -> None:
    while raw := await stream.readline():
        text = raw.decode("utf-8", "replace").rstrip()
        _lines.append(text)
        if any(word in text.lower() for word in _KEEP):
            _tell(f"engine: {text[:200]}")


async def _launch(model_id: str, path: Path, context: int, flags: dict[str, Any], rung: int):
    binary = find_binary()
    if binary is None:
        raise EngineNotFound("The local engine is not installed. Press Download the engine.")
    port = _free_port()
    args = engine_args.command(binary, path, model_id, port, context, flags, rung)
    proc = await make_process(*args)
    _proc[0] = proc
    if proc.stderr is not None:
        _tasks["read"] = asyncio.get_running_loop().create_task(_read(proc.stderr))
    url = f"http://127.0.0.1:{port}"
    deadline = time.monotonic() + HEALTH_TIMEOUT
    while time.monotonic() < deadline:
        if proc.returncode is not None:
            raise EngineFailed(f"llama-server exited with code {proc.returncode}")
        if await healthy(url):
            return url
        await asyncio.sleep(0.5)
    raise EngineFailed("llama-server did not become ready in time")


async def _kill() -> None:
    proc, _proc[0] = _proc[0], None
    for task in list(_tasks.values()):
        if task is not asyncio.current_task():
            task.cancel()
    _tasks.clear()
    if proc is not None and proc.returncode is None:
        proc.terminate()
        try:
            await asyncio.wait_for(proc.wait(), 10)
        except TimeoutError:
            proc.kill()


async def _watch(proc: Any) -> None:
    await proc.wait()
    if _proc[0] is proc and _state["state"] == "running":  # not a Stop: a crash
        _tell(f"engine: llama-server stopped (code {proc.returncode}). Starting it again.",
              state="starting")  # fmt: skip
        steady = time.time() - (_state["started_at"] or 0) >= STEADY_SECONDS
        await start(
            _state["model"],
            Path(_state["path"]),
            context=_state["context"],
            flags=_state["flags"],
            rung=_state["rung"] if steady else min(_state["rung"] + 1, LAST_RUNG),
        )


async def start(model_id: str, path: Path, *, context: int, flags: dict[str, Any],
                rung: int = 0) -> dict[str, Any]:  # fmt: skip
    """Stop any engine, start this model and wait until it serves. Never raises: a failure
    ends in the state ``failed`` with the reason."""
    _gen[0] += 1
    mine = _gen[0]
    await _kill()
    _tell(f"engine: starting {model_id}", state="starting", model=model_id, path=str(path),
          url=None, error=None, rung=rung, context=context, flags=flags)  # fmt: skip
    while True:
        try:
            url = await _launch(model_id, path, context, flags, rung)
        except EngineNotFound as err:
            _tell(f"engine: {err}", state="failed", error=str(err))
            return state()
        except (EngineFailed, OSError) as err:
            if mine != _gen[0]:  # a newer start or a Stop ended this engine: not a crash
                return state()
            await _kill()
            if rung >= LAST_RUNG:
                _tell(f"engine: {err}", state="failed", error=str(err))
                return state()
            rung += 1
            _tell(f"engine: {err}. Trying again on the processor.", rung=rung)
            continue
        if mine != _gen[0]:
            return state()
        _tell(f"engine: {model_id} is ready on {url}", state="running", url=url,
              started_at=int(time.time()), rung=rung)  # fmt: skip
        _tasks["watch"] = asyncio.get_running_loop().create_task(_watch(_proc[0]))
        return state()


async def stop() -> None:
    if _state["state"] == "stopped" and _proc[0] is None:
        return
    _state["state"] = "stopping"
    _gen[0] += 1
    await _kill()
    _tell("engine: stopped", state="stopped", url=None, model=None, error=None)


def clear_failure() -> None:
    """A failed engine becomes stopped (the engine files arrived: the old reason is stale)."""
    if _state["state"] == "failed":
        _tell(None, state="stopped", error=None)


def ensure(model_id: str, path: Path, *, context: int, flags: dict[str, Any]) -> None:
    """Start this model in the background unless it already runs or starts."""
    if _state["model"] == model_id and _state["state"] in ("running", "starting"):
        return
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        return  # no event loop (a script or a test without one): nothing to start
    _tasks["start"] = loop.create_task(start(model_id, path, context=context, flags=flags))


def reset() -> None:
    """Forget everything (tests). Does not stop a real process."""
    for task in _tasks.values():
        task.cancel()
    _tasks.clear()
    _proc[0] = None
    _listeners.clear()
    _lines.clear()
    _state.update(state="stopped", model=None, url=None, error=None, rung=0, context=None,
                  flags={}, started_at=None)  # fmt: skip
