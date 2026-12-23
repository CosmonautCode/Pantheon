"""What is worth looking at (plan 39, feature 16): how much each kind of event matters. The cinema
camera, "While you were away" and the Chronicle all choose by these weights, so they agree."""

from __future__ import annotations

from typing import Any

from app.foundation.common_service import seeded, village_time
from app.foundation.database_service.repositories import events, world_state

__all__ = ["WEIGHTS", "away", "best", "lines"]

WEIGHTS = {
    **dict.fromkeys(("died", "faded", "killed", "coup", "outbreak_started", "world_ended",
                     "scenario_over"), 100),
    **dict.fromkeys(("evacuation_ordered", "arson", "place_destroyed", "zombie_bite", "turned",
                     "attacked", "married", "verdict", "election_result"), 80),
    **dict.fromkeys(("fire_started", "strike", "fraud", "punched", "blackmailed", "detained",
                     "buried", "aid_landed", "ambition_reached", "treaty_broken",
                     "left_island", "newcomer_arrived"), 65),
    **dict.fromkeys(("event_held", "secret_out", "confronted", "stole", "broke_in", "fire_out",
                     "place_built", "election_opened", "proposal_passed", "loan_defaulted",
                     "treaty_signed", "freezing", "issue_named", "abroad_letter", "business_sold",
                     "boat_lost", "crew_found", "business_failed"), 50),
    **dict.fromkeys(("proposal_rejected", "proposal_submitted", "ruling", "fainted", "shoved",
                     "group_formed", "world_sickness", "skill_up", "abroad_news", "insulted",
                     "director", "treated"), 35),
    **dict.fromkeys(("adopted", "named_pet", "pet_mourns", "trip_back"), 30),
    **dict.fromkeys(("helped", "taught", "hugged", "mourned", "gave", "article_written"), 22),
    **dict.fromkeys(("announced", "said", "asked", "told"), 12),
}  # fmt: skip
_AWAY_DAYS, _CARDS, _WORTH = 3, 8, 35


def _moment(event: dict[str, Any]) -> dict[str, Any]:
    return {**{k: event[k] for k in ("id", "round", "kind", "text", "actor", "target", "place")},
            "time": village_time.label(event["round"]), "day": village_time.day_of(event["round"]),
            "night": village_time.is_night(event["round"])}  # fmt: skip


def best(found: list[dict[str, Any]], count: int) -> list[dict[str, Any]]:
    """The ``count`` that matter most, in the order they happened. The second of a kind on a day
    counts for less, so one long fight does not fill the page."""
    seen: dict[tuple[str, int], int] = {}
    scored = []
    for event in sorted(found, key=lambda e: (-WEIGHTS.get(e["kind"], 0), e["id"])):
        key = (event["kind"], village_time.day_of(event["round"]))
        seen[key] = seen.get(key, 0) + 1
        scored.append((WEIGHTS.get(event["kind"], 0) / seen[key], event))
    scored.sort(key=lambda pair: (-pair[0], pair[1]["id"]))
    chosen = [event for _score, event in scored[:count]]
    return [_moment(e) for e in sorted(chosen, key=lambda e: e["id"])]


def away(round_no: int) -> list[dict[str, Any]]:
    """The last days in a few cards, for someone who comes back to a world."""
    kinds = frozenset(k for k, weight in WEIGHTS.items() if weight >= _WORTH)
    since = max(0, round_no - _AWAY_DAYS * village_time.ROUNDS_PER_DAY)
    return best([e for e in events.since(since, kinds) if e["text"]], _CARDS)


def lines(found: list[dict[str, Any]], day: int, count: int) -> list[dict[str, Any]]:
    """What a few villagers said that day, word for word; the same ones each time."""
    said = [e for e in found if 30 <= len(e["data"].get("line") or "") <= 220]
    rng = seeded.rng(world_state.get_int("seed", 7), day, "quotes")
    chosen, speakers = [], set()
    for event in rng.sample(said, len(said)):
        if event["actor"] not in speakers and len(chosen) < count:
            speakers.add(event["actor"])
            chosen.append({**_moment(event), "line": event["data"]["line"]})
    return sorted(chosen, key=lambda e: e["id"])
