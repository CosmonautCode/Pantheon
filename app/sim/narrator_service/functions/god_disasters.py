"""God tools for disasters (doc 35, section 4): start and put out fires, send and recall aid,
build at once, destroy, start and cure the outbreak."""

from __future__ import annotations

from app.foundation.common_service import agents, seeded
from app.foundation.common_service.models.tools import Refused
from app.foundation.database_service.repositories import bodies, events
from app.sim.turn_service import get_turn_manager
from app.world.construction_service import get_construction_manager
from app.world.disaster_service import get_disaster_manager
from app.world.map_service import get_map_manager
from app.world.village_service import get_village_manager

__all__ = [
    "ACTIONS", "build_now", "cure_outbreak", "destroy", "outbreak", "put_out_fire", "recall_aid",
    "send_aid", "start_fire",
]  # fmt: skip

ACTIONS = ("start_fire", "put_out_fire", "send_aid", "recall_aid", "build_now", "destroy",
           "outbreak", "cure_outbreak")  # fmt: skip
_AID = ("medics", "firefighters", "food", "soldiers")


def _key(place: str) -> str:
    key = get_map_manager().resolve(place)
    if key is None:
        raise ValueError(f"no place called {place}")
    return key


def _say(round_no: int, kind: str, text: str, place: str | None = None, **data: object) -> int:
    return events.append(round_no, kind, actor="overseer", place=place, text=text,
                         data={"reach": "village", **data})  # fmt: skip


def start_fire(round_no: int, place: str, amount: int, message: str) -> int:
    """Set a building alight at fire level ``amount`` (1 to 100)."""
    key, disasters = _key(place), get_disaster_manager()
    if not disasters.can_burn(key):
        raise ValueError("only a standing building can burn")
    level = disasters.start_fire(key, max(1, min(100, amount or 30)), round_no)
    name = get_map_manager().place(key).name
    return _say(round_no, "overseer_fire", message or f"Fire breaks out at {name}.", key,
                level=level)  # fmt: skip


def put_out_fire(round_no: int, place: str, message: str) -> int:
    """Put out the fire at ``place``, or every fire when ``place`` is "all"."""
    disasters = get_disaster_manager()
    keys = list(disasters.fires()) if place.strip().lower() == "all" else [_key(place)]
    for key in keys:
        disasters.put_out(key, round_no)
    text = message or ("Rain from a clear sky: every fire is out." if place == "all"
                       else "The fire dies down as if smothered.")  # fmt: skip
    return _say(round_no, "overseer_fire_out", text, places=keys)


def send_aid(round_no: int, key: str, message: str) -> int:
    """Aid from the Mainland, free and at once (lands on the Square without a Helipad).
    The governor is alerted and decides: direct them, or send them away."""
    if key not in _AID:
        raise ValueError(f"aid is one of {', '.join(_AID)}")
    for slug, text in get_disaster_manager().send_aid(key, round_no).items():
        get_turn_manager().alert(slug, text)
    return _say(round_no, "overseer_aid", message or f"A helicopter is coming with {key}.")


def recall_aid(round_no: int, message: str) -> int:
    count = get_disaster_manager().recall_aid(round_no)
    return _say(round_no, "overseer_aid_recalled", message or f"{count} helicopter crews "
                "are called back.")  # fmt: skip


def build_now(round_no: int, place: str, x: int | None, y: int | None, message: str) -> int:
    """A place stands at once with its top-left tile at `(x, y)` (chosen on the map), or on
    the best free site without them; a ruin is whole again where it stands."""
    kind = "_".join(place.strip().lower().removeprefix("the ").split())
    kind = "home" if kind in ("house", "home") else (get_map_manager().resolve(kind) or kind)
    try:
        at = (int(x), int(y)) if x is not None and y is not None else None
        line = get_construction_manager().build_now(kind, round_no, at)
    except Refused as err:
        raise ValueError(str(err)) from err
    return _say(round_no, "overseer_built", message or line)


def destroy(round_no: int, place: str, message: str) -> int:
    key = _key(place)
    get_village_manager().set_condition(key, 0)
    name = get_map_manager().place(key).name
    return _say(round_no, "place_destroyed", message or f"{name.capitalize()} falls in a heap "
                "of rubble.", key)  # fmt: skip


def outbreak(round_no: int, agent: str | None, message: str) -> int:
    """Patient zero: the villager named, or one at random."""
    living = [b.slug for b in bodies.living() if b.status not in ("away", "zombie")
              and not agents.is_player(b.slug)]  # fmt: skip
    slug = agents.slug_for(agent) if agent else None
    if slug is None:
        if not living:
            raise ValueError("there is nobody left to bite")
        slug = seeded.rng(get_village_manager().seed(), round_no, "patient_zero").choice(living)
    get_disaster_manager().start_outbreak(slug, round_no)
    return _say(round_no, "overseer_outbreak", message or "Something is wrong on the island.")


def cure_outbreak(round_no: int, message: str) -> int:
    count = get_disaster_manager().cure_outbreak(round_no)
    return _say(round_no, "overseer_cure", message or f"The sickness lifts: {count} are cured.")
