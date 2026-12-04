"""Short-term recall for the "where" layer: what today has already brought (the boat and its
cargo), and the lines this villager has already said lately, so nobody asks twice."""

from __future__ import annotations

from app.foundation.common_service import village_time
from app.foundation.database_service.repositories import events

__all__ = ["already_said", "today"]

_SPEECH = ("said", "asked", "whispered", "told", "announced", "group_said")
_SAID_HOURS, _SAID_MAX = 8, 6


def today(round_no: int) -> str | None:
    """The boat today: when it came, what it unloaded, whether it is still in."""
    day = village_time.day_of(round_no)
    found = [e for e in events.latest(300) if e["kind"] in ("boat_docked", "boat_missed")
             and village_time.day_of(e["round"]) == day]  # fmt: skip
    if not found:
        return None
    e = found[-1]
    if e["kind"] == "boat_missed":
        return "Today: the supply boat did not come, so nothing new reached the Market."
    cargo = e["data"].get("cargo") or {}
    listed = ", ".join(f"{n} {k}" for k, n in cargo.items()) or "nothing"
    when = village_time.label(e["round"]).split(", ")[-1]
    return (f"Today: the supply boat docked at {when} and unloaded {listed} for the Market. "
            "Everyone has heard this; you do not need to ask about it.")  # fmt: skip


def already_said(slug: str, round_no: int) -> str | None:
    """This villager's own recent lines, newest last."""
    lines = []
    for e in events.latest(400):
        if e["actor"] == slug and e["kind"] in _SPEECH and e["round"] >= round_no - _SAID_HOURS:
            line = e["data"].get("line") or e["text"]
            lines.append(f'- {village_time.label(e["round"]).split(", ")[-1]}: "{line[:140]}"')
    if not lines:
        return None
    return ("You already said (do not repeat or re-ask these; build on them instead):\n"
            + "\n".join(lines[-_SAID_MAX:]))  # fmt: skip
