"""Facade of the lab domain: make, play, stop and read experiments."""

from __future__ import annotations

from typing import Any

from app.config import APP_VERSION, Settings
from app.fleet.lab_service.functions import estimate as lab_estimate
from app.fleet.lab_service.functions import queue as lab_queue
from app.fleet.lab_service.functions import results as lab_results
from app.fleet.lab_service.functions import setup as lab_setup
from app.fleet.lab_service.functions import store as lab_store
from app.fleet.lab_service.models import LabSpec
from app.fleet.runtime_service import get_runtime_manager

__all__ = ["LabManager"]


class LabManager:
    """Plays the same world several times; stateless."""

    def experiments(self, settings: Settings) -> dict[str, Any]:
        found = [lab_results.found(settings, i) for i in lab_store.all_ids(settings)]
        return {"running": lab_queue.running(), "experiments": found, "version": APP_VERSION,
                "minutes_per_hour": lab_estimate.pace(settings)}  # fmt: skip

    def running(self) -> str | None:
        return lab_queue.running()

    def add(self, settings: Settings, spec: LabSpec) -> str:
        """Keep an experiment. Raises ``ValueError`` when a side cannot be played."""
        return lab_store.add(settings, spec, lab_setup.settings_of(spec))

    def benchmark(self) -> LabSpec:
        """The same small world for every version of the app."""
        return lab_setup.benchmark()

    async def start(self, settings: Settings, lab_id: str) -> None:
        """Play it, or what is left of it. The open simulation is closed first: one world and one
        model at a time."""
        runtime = get_runtime_manager()
        await runtime.close_simulation()
        await runtime.stop_local_engine()  # its worlds start their own
        lab_queue.start(settings, lab_id)

    async def stop(self) -> None:
        await lab_queue.stop()

    async def delete(self, settings: Settings, lab_id: str) -> None:
        """The experiment and the worlds it played."""
        if lab_queue.running() == lab_id:
            await lab_queue.stop()
        for job in lab_store.jobs(settings, lab_id):
            sim_id = lab_store.read_job(job)["sim_id"]
            if sim_id:
                await get_runtime_manager().delete_simulation(settings, sim_id)
        lab_store.delete(settings, lab_id)
