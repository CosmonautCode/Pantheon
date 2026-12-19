"""One world of an experiment, played to its end in a process of its own (the app keeps its open
world in module state). It has no window and no server. Started by ``queue.py``:

    python -m app.fleet.lab_service.functions.worker <job.json>

A file called ``alive`` beside the job is touched by the app while it watches. When that grows old,
the app is gone or wants a stop, so this process closes its world properly and leaves.
"""

from __future__ import annotations

import asyncio
import logging
import os
import sys
import time
from pathlib import Path

from app.config import get_settings
from app.fleet.lab_service.functions import store
from app.fleet.runtime_service import get_runtime_manager

__all__ = ["ALIVE", "STALE", "main", "wanted"]

ALIVE, STALE = "alive", 30.0  # seconds without a sign of the app


def wanted(job: Path) -> bool:
    try:
        return time.time() - (job.parent / ALIVE).stat().st_mtime < STALE
    except OSError:
        return False


async def _play(path: Path) -> None:
    job = store.read_job(path)

    def note(**fields: object) -> None:
        job.update(fields)
        store.write_job(path, job)

    note(state="playing", error=None)
    try:
        over = await get_runtime_manager().play_unwatched(
            get_settings(), job, hours=24 * job["days"], note=note, wanted=lambda: wanted(path)
        )
        note(state="done" if over else "stopped")
    except (KeyError, ValueError, OSError, RuntimeError) as err:
        logging.getLogger(__name__).exception("The run failed")
        note(state="failed", error=str(err)[:300])
    finally:
        await get_runtime_manager().close()


def main(argv: list[str]) -> None:
    path = Path(argv[0])
    logging.basicConfig(level="INFO", format="%(asctime)s %(levelname)s %(message)s",
                        filename=path.with_suffix(".log"), encoding="utf-8")  # fmt: skip
    model = store.read_job(path)["model"]
    if model:  # the environment wins over the app's own model (``world.configure_model``)
        os.environ["PANTHEON_LLM_MODEL"] = model
    asyncio.run(_play(path))


if __name__ == "__main__":
    main(sys.argv[1:])
