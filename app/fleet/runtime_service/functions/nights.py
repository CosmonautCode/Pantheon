"""Keep the world once a night (plan 39, feature 17), between two hours, when no turn is running."""

from __future__ import annotations

import asyncio

from app.fleet.runtime_service.functions import simulations, snapshots

__all__ = ["keep"]


async def keep(round_no: int) -> None:
    """The snapshot of the open simulation, when hour ``round_no`` is the one to keep. The files are
    copied in a worker thread, so the page stays alive meanwhile."""
    own = simulations.current()[1]
    if own is None or not snapshots.due(round_no):
        return
    await asyncio.to_thread(snapshots.take, own, snapshots.describe(round_no))
