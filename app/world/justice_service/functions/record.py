"""The Warden's record of crimes (doc 05 section 8): which crimes in the event log a complaint
is about, and which were tried already.

A complaint may be filed for someone else (an officer for the victim): a crime counts when its
victim is the filer or is named in the complaint. A crime is tried once: the crimes behind an
upheld ruling are kept in ``world_state["ruled_crimes"]`` and count for no later complaint.
"""

from __future__ import annotations

import json
import re

from app import defaults
from app.foundation.common_service import agents
from app.foundation.database_service.repositories import events, world_state
from app.world.justice_service.functions import enforcement

__all__ = [
    "KEEP_RULED", "LOOKBACK", "already_ruled", "deeds", "evidence", "mark_ruled", "victim_of",
]  # fmt: skip

_EVENT_ID = re.compile(r"\(event #(\d+)\)")
LOOKBACK = 48
KEEP_RULED = 500  # crime event ids remembered as already tried
_DEEDS = {"stole": "stole from {}", "broke_in": "broke in at the home of {}",
          "vandalised": "vandalised the property of {}"}  # fmt: skip


def victim_of(event: dict) -> str | None:
    return event["data"].get("victim", event["target"])


def _ruled() -> set[int]:
    return set(json.loads(world_state.get("ruled_crimes") or "[]"))


def mark_ruled(found: list[dict]) -> None:
    done = json.loads(world_state.get("ruled_crimes") or "[]") + [e["id"] for e in found]
    world_state.set_value("ruled_crimes", json.dumps(done[-KEEP_RULED:]))


def _names(slug: str | None, text: str) -> bool:
    """Whether ``text`` names villager ``slug`` (by first name)."""
    if slug not in agents.slugs():
        return False
    first = agents.name_of(slug).split()[0].lower()
    return re.search(rf"\b{re.escape(first)}\b", text.lower()) is not None


def _matching(complaint: dict) -> list[dict]:
    """Crimes behind the complaint, tried before or not. A report of a witnessed crime
    (doc 35) names its event: that event is the evidence."""
    found = _EVENT_ID.search(complaint["what"] or "")
    if found or complaint["filer"] == enforcement.VILLAGE:
        event = events.get(int(found.group(1))) if found else None
        return [event] if event and event["actor"] == complaint["accused"] else []
    return [
        e for e in events.latest(500)
        if e["actor"] == complaint["accused"] and e["kind"] in defaults.CRIMES
        and (victim_of(e) == complaint["filer"] or _names(victim_of(e), complaint["what"] or ""))
        and complaint["round"] - LOOKBACK <= e["round"] <= complaint["round"]
    ]  # fmt: skip


def evidence(complaint: dict) -> list[dict]:
    """Crimes the log shows by the accused against the filer, or against a victim the complaint
    names, close to the complaint and not tried before."""
    ruled = _ruled()
    return [e for e in _matching(complaint) if e["id"] not in ruled]


def already_ruled(complaint: dict) -> bool:
    """The crimes this complaint is about were all tried before (and there are some)."""
    found = _matching(complaint)
    return bool(found) and all(e["id"] in _ruled() for e in found)


def deeds(found: list[dict]) -> str:
    """``stole from Moba Hale, punched Rex Calder``: each crime and its victim."""
    parts = []
    for e in found:
        victim = victim_of(e)
        who = agents.name_of(victim) if victim in agents.slugs() else "someone"
        part = _DEEDS.get(e["kind"], e["kind"].replace("_", " ") + " {}").format(who)
        if part not in parts:
            parts.append(part)
    return ", ".join(parts)
