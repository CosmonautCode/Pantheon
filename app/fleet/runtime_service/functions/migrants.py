"""People from the other island come ashore (plan 39): real villagers, through the same door as any
newcomer. With nobody left in the library to play them, they travel on to the Mainland."""

from __future__ import annotations

from app.fleet.runtime_service.functions import newcomer, simulations
from app.foundation.common_service import seeded
from app.foundation.database_service.repositories import events
from app.world.neighbour_service import get_neighbour_manager
from app.world.village_service import get_village_manager

__all__ = ["on_round"]


async def on_round(round_no: int) -> None:
    own, village = simulations.current()[1], get_village_manager()
    if own is None or not village.boat_docked():
        return
    for n in range(get_neighbour_manager().take_arrivals()):
        waiting = newcomer.candidates(own.LIBRARY_DIR)
        if not waiting:
            events.append(round_no, "abroad_news", actor="neighbour", place="port",
                          text="The people from the other island travel on to the Mainland.",
                          data={"reach": "village"})  # fmt: skip
            return
        who = seeded.rng(village.seed(), round_no, "migrant", str(n)).choice(waiting)
        newcomer.bring(own, own.LIBRARY_DIR, who["slug"])
