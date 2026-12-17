"""The supply boat: it docks at the Harbour at 06:00 and stays three hours, unless a storm
or a shortage keeps it away. While it is in, the boat sells what the island cannot make.
"""

from __future__ import annotations

from app.foundation.common_service import village_time
from app.foundation.database_service.repositories import events, world_state
from app.world.map_service import get_map_manager
from app.world.village_service.functions import clock, closures, market

__all__ = ["ARRIVES", "STAYS", "charter", "docked", "on_round"]

ARRIVES, STAYS = 6, 3


def docked(round_no: int | None = None) -> bool:
    now = clock.current_round() if round_no is None else round_no
    return world_state.get_int("boat_until", -1) > now


def charter(round_no: int | None = None) -> bool:
    """A charter boat at the pier (doc 34: it brought a newcomer). Drawn only; no trade."""
    now = clock.current_round() if round_no is None else round_no
    return world_state.get_int("charter_until", -1) > now


def on_round(round_no: int) -> None:
    if village_time.hour_of(round_no) != ARRIVES:
        return
    weather = get_map_manager().weather(clock.seed(), round_no)
    if weather == "storm" or "market" in closures.closed_now(round_no):
        events.append(
            round_no,
            "boat_missed",
            actor="boat",
            place="port",
            text="The supply boat did not come today: no imports and no buyer for exports.",
            data={"reach": "village"},
        )
        return
    world_state.set_value("boat_until", round_no + STAYS)
    cargo = market.unload()
    listed = ", ".join(f"{n} {k}" for k, n in cargo.items()) or "nothing"
    events.append(
        round_no,
        "boat_docked",
        actor="boat",
        place="port",
        text=f"The supply boat has docked at the Harbour until 09:00 with {listed} for sale. "
        "It also buys the island's goods (fish, apples, crafts) for the Mainland.",
        data={"reach": "village", "cargo": cargo},
    )
