"""The app with no server, for the desktop window (plan 33, D3 and D9).

``Host`` runs the app on an event loop in its own thread, as uvicorn did. The window calls two
methods, which pywebview runs on its own threads: ``call`` (any ``/api/`` request) and
``save_event_log``. Each hands its work to the loop and waits for the answer, with no time limit,
as a request over HTTP has none (a player turn can take long).
"""

from __future__ import annotations

import asyncio
import base64
import contextlib
import logging
import threading
from collections.abc import Callable
from contextlib import AbstractAsyncContextManager
from pathlib import Path

import httpx
from fastapi import FastAPI

from app.api.bridge import dispatch, events

__all__ = ["EXPORT_NAME", "Host"]

EXPORT_NAME = "pantheon-events.jsonl"
STATS_NAME = "pantheon-stats.json"  # doc 34: the stats of an ended world


class Host:
    """The app, its world and the event pump, on one loop in a thread of their own."""

    def __init__(
        self,
        app: FastAPI,
        world: Callable[[], AbstractAsyncContextManager[None]],
        *,
        push: Callable[[str], object],
        ask_path: Callable[[str], str | None],
        ask_open: Callable[[str], str | None] = lambda kinds: None,
    ) -> None:
        self._app = app
        self._world = world  # opens and closes the world around the app (main.world_open)
        self._push = push  # sends a JSON list of events to the window
        self._ask_path = ask_path  # asks where to save a file; None when the user cancels
        self._ask_open = ask_open  # asks for a file to open; None when the user cancels
        self._ready = threading.Event()
        self._error: BaseException | None = None
        self._loop: asyncio.AbstractEventLoop | None = None
        self._stop: asyncio.Event | None = None
        self._client: httpx.AsyncClient | None = None
        self._thread = threading.Thread(target=self._main, name="app", daemon=True)

    def start(self, timeout: float) -> None:
        """Start the app. Raises the error that stopped it, or TimeoutError."""
        self._thread.start()
        if not self._ready.wait(timeout):
            raise TimeoutError("the app did not start")
        if self._error is not None:
            raise self._error

    def stop(self, timeout: float) -> None:
        """Close the world and stop the loop. Waits at most ``timeout`` seconds."""
        if self._loop is not None and self._stop is not None:
            self._loop.call_soon_threadsafe(self._stop.set)
        self._thread.join(timeout)

    def call(
        self, method: str, path: str, body: str | None = None, content_type: str | None = None
    ) -> dict:
        """One request from the page. Returns ``{status, body, type}``."""
        if self._loop is None or self._client is None:
            return dispatch.reply(503, "the app is not running")
        work = dispatch.send(self._client, method, path, body, content_type)
        return asyncio.run_coroutine_threadsafe(work, self._loop).result()

    def save_event_log(self) -> dict:
        """Ask where to save the event log, then write it there. ``{saved}`` is the path, or
        None when the user cancelled; ``{detail}`` says why it failed."""
        return self._save(EXPORT_NAME, "/api/events/export")

    def save_stats(self) -> dict:
        """The same for the ending's stats (doc 34)."""
        return self._save(STATS_NAME, "/api/world/ending")

    def save_file(self, name: str, content: str) -> dict:
        """A file the page made (a chronicle, a clip), as base64: the user chooses where it goes.
        Only the last part of ``name`` is offered, so it cannot point anywhere itself."""
        target = self._ask_path(Path(name).name)
        if not target:
            return {"saved": None}
        try:
            Path(target).write_bytes(base64.b64decode(content, validate=True))
        except (OSError, ValueError) as err:
            return {"saved": None, "detail": str(err)}
        return {"saved": str(target)}

    def save_simulation(self, sim_id: str) -> dict:
        """A whole simulation as one file, where the user chooses (plan 39): the bytes go from the
        app to the disk here, never through the page."""
        target = self._ask_path(f"{Path(sim_id).name}.pantheon")
        if not target:
            return {"saved": None}
        return self._run(self._download(f"/api/share/sims/{sim_id}/file", Path(target)))

    def open_simulation_file(self) -> dict:
        """Ask for a shared simulation file and hand it to the app. Returns what it holds (with a
        token to add it), ``{}`` when the user cancelled, or ``{detail}``."""
        source = self._ask_open("Pantheon simulation (*.pantheon)")
        if not source:
            return {}
        return self._run(self._upload(Path(source)))

    def _run(self, work) -> dict:
        if self._loop is None or self._client is None:
            return {"detail": "the app is not running"}
        return asyncio.run_coroutine_threadsafe(work, self._loop).result()

    async def _download(self, path: str, target: Path) -> dict:
        async with self._client.stream("GET", path) as answer:
            if answer.status_code != 200:
                return {"saved": None, "detail": (await answer.aread()).decode(errors="replace")}
            with target.open("wb") as out:
                async for chunk in answer.aiter_bytes():
                    out.write(chunk)
        return {"saved": str(target)}

    async def _upload(self, source: Path) -> dict:
        try:
            body = source.read_bytes()
        except OSError as err:
            return {"detail": str(err)}
        answer = await self._client.post("/api/share/sims/upload", content=body)
        found = answer.json()
        return found if answer.status_code == 200 else {"detail": found.get("detail", "refused")}

    def _save(self, name: str, path: str) -> dict:
        target = self._ask_path(name)
        if not target:
            return {"saved": None}
        answer = self.call("GET", path)
        if answer["status"] != 200:
            return {"saved": None, "detail": answer["body"]}
        try:
            Path(target).write_text(answer["body"], encoding="utf-8")
        except OSError as err:
            return {"saved": None, "detail": str(err)}
        return {"saved": str(target)}

    def _main(self) -> None:
        try:
            asyncio.run(self._run())
        except Exception as err:  # the boundary: start() raises it in the window's thread
            logging.getLogger(__name__).exception("the app stopped")
            self._error = err
        finally:
            self._loop = None
            self._ready.set()

    async def _run(self) -> None:
        self._stop = asyncio.Event()
        transport = httpx.ASGITransport(app=self._app)
        async with (
            self._world(),
            self._app.router.lifespan_context(self._app),
            httpx.AsyncClient(transport=transport, base_url=dispatch.BASE_URL) as client,
        ):
            self._client = client
            self._loop = asyncio.get_running_loop()
            pump = asyncio.create_task(events.pump(self._push))
            self._ready.set()
            try:
                await self._stop.wait()
            finally:
                self._client = None
                pump.cancel()
                with contextlib.suppress(asyncio.CancelledError):
                    await pump
