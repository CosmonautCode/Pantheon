"""World events (doc 02): rare stresses with real effects. The Overseer can trigger them from
the Desk, and the Story Director plays some of them (``director.py``).
"""

from __future__ import annotations

from app.foundation.common_service import seeded
from app.foundation.database_service.repositories import bodies, events, items
from app.world.disaster_service import get_disaster_manager
from app.world.governance_service import get_governance_manager
from app.world.village_service import get_village_manager

__all__ = ["KINDS", "trigger"]

KINDS = ("sickness", "shortage", "found_item", "glitch", "festival", "bounty", "fire",
         "plague_boat")  # fmt: skip
_FIRE_AT = ("workshop", "press", "library", "cafe", "watch_house")
_FOUND = ("lantern", "book", "toolkit", "medicine")


def _living() -> list:
    return bodies.living()


def _plague_boat(round_no: int, rng, living: list, text: str | None) -> int:
    """Plan 39: a sick ship. With the Harbour closed nobody comes ashore, and nobody catches it."""
    shut = get_village_manager().closed_now() | get_governance_manager().closed_places()
    if "port" in shut:
        return events.append(round_no, "world_plague_turned", actor="overseer", place="port",
                             text="A ship with sick people aboard finds the Harbour closed, and "
                             "sails on.", data={"reach": "village"})  # fmt: skip
    well = [b for b in living if not b.sick and b.status not in ("away", "zombie")]
    caught = rng.sample(well, min(2, len(well)))
    for body in caught:
        bodies.update(body.slug, sick=True)
    names = " and ".join(b.first_name for b in caught)
    return events.append(round_no, "world_sickness", actor="overseer", place="port",
                         text=text or f"A ship lands with sick people aboard. {names} helped them "
                         "ashore, and now they cough too. Closing the Harbour would keep the next "
                         "ship away.", data={"reach": "village"})  # fmt: skip


def trigger(kind: str, round_no: int, text: str | None = None) -> int:
    """Make ``kind`` happen. Returns the event id. Unknown kinds only announce ``text``."""
    village = get_village_manager()
    rng = seeded.rng(village.seed(), round_no, "world_event", kind)
    living = _living()
    if kind == "sickness" and living:
        patient = rng.choice(living)
        bodies.update(patient.slug, sick=True)
        return events.append(
            round_no,
            "world_sickness",
            actor="overseer",
            target=patient.slug,
            text=text or "A cough is going round the village.",
            data={"reach": "village"},
        )
    if kind == "plague_boat" and living:
        return _plague_boat(round_no, rng, living, text)
    if kind == "shortage":
        village.close_for("market", round_no + 6)
        return events.append(
            round_no,
            "world_shortage",
            actor="overseer",
            place="market",
            text=text or "No carts came today: the Market is shut for 6 hours.",
            data={"reach": "village"},
        )
    if kind == "found_item" and living:
        finder, found = rng.choice(living), rng.choice(_FOUND)
        items.add(found, finder.slug)
        return events.append(
            round_no,
            "world_found_item",
            actor="overseer",
            target=finder.slug,
            place=finder.place,
            public=False,
            text=text or f"You found a {found} lying in the grass.",
        )
    if kind == "glitch" and living:
        witness = rng.choice(living)
        return events.append(
            round_no,
            "world_glitch",
            actor="overseer",
            target=witness.slug,
            place=witness.place,
            public=False,
            text=text or "For a moment the world froze, and only you saw it.",
        )
    if kind == "festival":
        for body in living:
            bodies.add_stats(body.slug, mood=10, social=5)
        return events.append(
            round_no,
            "world_festival",
            actor="overseer",
            place="square",
            text=text or "Bunting appears overnight: the village is in a festive mood.",
            data={"reach": "village"},
        )
    if kind == "bounty":
        for body in living:
            items.add("apple", body.slug)
            items.add("bread", body.slug)
        return events.append(
            round_no,
            "world_bounty",
            actor="overseer",
            text=text or "A bountiful morning: everyone finds apples and bread.",
            data={"reach": "village"},
        )
    if kind == "fire":  # doc 35: a real fire that grows each hour until it is put out
        disasters = get_disaster_manager()
        choices = [p for p in _FIRE_AT if disasters.can_burn(p)]
        place = rng.choice(choices) if choices else None
        if place:
            disasters.start_fire(place, 30, round_no)
        return events.append(
            round_no,
            "world_fire",
            actor="overseer",
            place=place,
            text=text
            or (
                f"Fire! The {place.replace('_', ' ')} is burning."
                if place
                else "There was nothing left to burn."
            ),  # fmt: skip
            data={"reach": "village"},
        )
    return events.append(
        round_no, f"world_{kind}", actor="overseer", text=text or kind, data={"reach": "village"}
    )
