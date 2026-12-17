"""What can be heard, and from how far (doc 35: zombies follow sound). Every noisy event of the
last hour has a loudness and a range in tiles; a zombie hears what is in range and goes to the
loudest, with nearer noises counting more. Whispers and sleep make no sound."""

from __future__ import annotations

from app.foundation.database_service.repositories import events
from app.world.map_service import get_map_manager

__all__ = ["LOUD", "heard"]

WHOLE_ISLAND = 999
LOUD = {  # event kind: (loudness, range in tiles)
    "shot": (10, WHOLE_ISLAND), "zombie_shot": (10, WHOLE_ISLAND),
    "fire_alarm": (10, WHOLE_ISLAND), "aid_landed": (10, WHOLE_ISLAND),
    "punched": (6, 12), "shoved": (6, 12), "attacked": (6, 12), "fought_zombie": (6, 12),
    "fire_started": (6, 12), "doused": (5, 12), "worked": (3, 8),
    "announced": (4, 8), "event_held": (4, 8), "drank": (3, 8), "said": (2, 4), "asked": (2, 4),
    "told": (2, 4), "emote": (1, 3),
}  # fmt: skip


def heard(place: str, round_no: int) -> list[tuple[str, float]]:
    """The places a zombie at ``place`` hears this hour, loudest first, with their scores."""
    maps, scores = get_map_manager(), {}
    recent = [e for e in events.latest(300) if e["round"] >= round_no - 1 and e.get("place")]
    for event in recent:
        loud = LOUD.get(event["kind"])
        if loud is None or not maps.exists(event["place"]):
            continue
        distance = 0 if event["place"] == place else maps.distance(place, event["place"])
        if distance > loud[1]:
            continue
        score = loud[0] / (1 + distance / 4)
        scores[event["place"]] = max(scores.get(event["place"], 0), score)
    return sorted(scores.items(), key=lambda kv: -kv[1])
