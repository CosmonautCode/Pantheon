"""Plays an experiment's worlds one after another, each in its own process. One experiment at a
time: the provider's rate limit, or the one graphics card, is what limits the speed."""

from __future__ import annotations

import asyncio
import logging
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

from app.config import APP_DIR, Settings
from app.fleet.lab_service.functions import store, worker

__all__ = ["FLAG", "running", "start", "stop"]

FLAG = "--lab-run"  # the desktop exe is its own Python: this tells it to play a job
GRACE = 60.0  # seconds a process gets to close its world
logger = logging.getLogger(__name__)
_now: dict[str, Any] = {"id": None, "task": None}


def running() -> str | None:
    """The experiment being played, or ``None``."""
    task = _now["task"]
    return _now["id"] if task is not None and not task.done() else None


def _command(job: Path) -> list[str]:
    if getattr(sys, "frozen", False):
        return [sys.executable, FLAG, str(job)]
    return [sys.executable, "-m", "app.fleet.lab_service.functions.worker", str(job)]


def _spawn(settings: Settings, job: Path) -> subprocess.Popen:
    data = str((settings.APP_DATA_DIR or settings.DATA_DIR).resolve())
    env = {**os.environ, "PANTHEON_DATA_DIR": data, "PANTHEON_APP_DATA_DIR": data}
    hidden = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
    return subprocess.Popen(_command(job), cwd=APP_DIR.parent, env=env, creationflags=hidden,
                            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                            stderr=subprocess.DEVNULL)  # fmt: skip


async def _end(process: subprocess.Popen, alive: Path) -> None:
    """Ask it to close its world; only one that does not is ended."""
    alive.unlink(missing_ok=True)
    try:
        await asyncio.to_thread(process.wait, GRACE)
    except subprocess.TimeoutExpired:
        logger.warning("A lab run did not close in time")
        process.kill()


async def _watch(settings: Settings, job: Path) -> None:
    alive = job.parent / worker.ALIVE
    alive.touch()
    process = _spawn(settings, job)
    try:
        while process.poll() is None:
            alive.touch()
            await asyncio.sleep(1)
    finally:
        if process.poll() is None:
            await asyncio.shield(_end(process, alive))
    found = store.read_job(job)
    if found["state"] == "playing":  # it went down without a word
        store.write_job(job, {**found, "state": "failed", "error": "The process stopped. See "
                              f"{job.with_suffix('.log').name}."})  # fmt: skip


async def _play(settings: Settings, lab_id: str) -> None:
    for job in store.jobs(settings, lab_id):
        if store.read_job(job)["state"] != "done":
            await _watch(settings, job)


def start(settings: Settings, lab_id: str) -> None:
    """Play what is left of it. Raises ``ValueError`` while another is being played."""
    if running():
        raise ValueError("the Lab is already playing an experiment")
    store.folder(settings, lab_id)
    task = asyncio.create_task(_play(settings, lab_id), name="lab")
    _now.update(id=lab_id, task=task)


async def stop() -> None:
    """Stop and keep what was played: it can go on later."""
    task = _now["task"]
    if task is None or task.done():
        return
    task.cancel()
    try:
        await task
    except asyncio.CancelledError:
        pass
    _now.update(id=None, task=None)
