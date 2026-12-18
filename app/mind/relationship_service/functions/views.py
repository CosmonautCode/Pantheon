"""How the current agent sees the others, as prompt lines."""

from __future__ import annotations

import json

from app.foundation.common_service import agents, village_time
from app.foundation.database_service.repositories import relationships

__all__ = ["NEUTRAL", "add_note", "describe", "people_lines", "row"]


# How a villager stands with someone they have no row for (themselves: no row is kept).
NEUTRAL = {"trust": 50, "feeling": 0, "level": "acquaintance", "romance": 0, "opinion": None,
           "interactions": 0, "since_review": 0, "notes": "[]"}  # fmt: skip


def row(other: str) -> dict:
    found = relationships.get(other)
    if found is None:
        relationships.ensure(other)
        found = relationships.get(other) or {"other": other, **NEUTRAL}
    return found


def _feeling_word(feeling: int) -> str:
    if feeling >= 40:
        return "fond of"
    if feeling >= 10:
        return "warm toward"
    if feeling <= -40:
        return "hostile to"
    if feeling <= -10:
        return "cool toward"
    return "neutral about"


def describe(other: str, *, full: bool = False) -> str:
    data = row(other)
    prof = agents.profile(other)
    text = (
        f"{prof.name} ({prof.role}): {data['level']}, trust {data['trust']}, "
        f"you feel {_feeling_word(data['feeling'])} them"
    )
    if data.get("romance", 0) >= 60:
        text += ". You are in love with them"
    elif data.get("romance", 0) >= 30:
        text += ". You are drawn to them romantically"
    if data.get("opinion"):
        text += f". You think: {data['opinion']}"
    if data.get("last_seen_place") and data.get("last_seen_round") is not None:
        seen = village_time.label(data["last_seen_round"])
        text += f". Last seen at {data['last_seen_place']} ({seen})"
    notes = json.loads(data.get("notes") or "[]")
    if full and notes:
        text += ". Notes: " + "; ".join(notes[-3:])
    return text


def people_lines(exclude: set[str]) -> list[str]:
    """One line per other villager, strongest relationships first."""
    me = agents.current()
    others = [p.slug for p in agents.profiles() if p.slug != me and p.slug not in exclude]
    rows = {o: row(o) for o in others}
    ordered = sorted(others, key=lambda o: abs(rows[o]["trust"] - 50) + abs(rows[o]["feeling"]),
                     reverse=True)  # fmt: skip
    return [describe(o) for o in ordered]


def add_note(other: str, note: str) -> None:
    data = row(other)
    notes = json.loads(data.get("notes") or "[]")
    notes.append(note.strip()[:200])
    relationships.update(other, notes=json.dumps(notes[-10:]))
