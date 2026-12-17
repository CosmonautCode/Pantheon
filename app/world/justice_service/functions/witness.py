"""Who saw a crime (doc 35, the user's rule of 2026-12-16): crimes are no longer charged by
themselves. Each round, every new crime in the log (a crime kind, or an act a law bans) is
noted with its witnesses: the villagers awake at that place, and the victim. A witness is told
to report it to the constable or the watchman. An officer who saw it reports it at once.

A report is a complaint with the status ``reported``: the Warden does not rule on it until an
officer finds the suspect and arrests them (``arrest.py``).

State: ``world_state["witnessed"]`` [{event, accused, kind, place, round, witnesses}] and
``world_state["witness_seen"]`` (the last event id looked at).
"""

from __future__ import annotations

import json

from app import defaults
from app.foundation.common_service import agents
from app.foundation.database_service.repositories import bodies, events, justice, town, world_state
from app.world.justice_service.functions import enforcement

__all__ = ["KEEP", "crimes_seen_by", "mark_reported", "officers", "on_round", "report", "todo"]

KEEP = 200  # crimes remembered
_WORDS = {"punched": "punch", "shoved": "shove", "stole": "steal from", "insulted": "insult",
          "broke_in": "break in at", "vandalised": "vandalise", "attacked": "attack",
          "killed": "kill", "broke_curfew": "break the curfew at",
          "arson": "set fire to"}  # fmt: skip


def officers() -> set[str]:
    """Who may arrest: the constable, and the watchman (whose own place is the Watch House)."""
    found = {town.holder("constable")}
    found |= {p.slug for p in agents.profiles() if "watch" in (p.role or "").lower()}
    return {s for s in found if s and (body := bodies.get(s)) and not body.is_dead}


def _load() -> list[dict]:
    return json.loads(world_state.get("witnessed") or "[]")


def _is_crime(event: dict) -> bool:
    return event["kind"] in defaults.CRIMES or enforcement.broken(event) is not None


def _describe(entry: dict) -> str:
    what = _WORDS.get(entry["kind"], entry["kind"].replace("_", " "))
    victim = f" {agents.name_of(entry['victim'])}" if entry.get("victim") else ""
    return f"{agents.name_of(entry['accused'])} {what}{victim}"


def report(entry: dict, filer: str, round_no: int) -> int | None:
    """File ``entry`` as a report (once per crime). Returns the complaint id, or ``None``."""
    if entry.get("report"):
        return None
    what = f"Reported: {_describe(entry)} (event #{entry['event']})"
    cid = justice.add_complaint(filer, entry["accused"], what, round_no)
    justice.set_status(cid, "reported")
    entry["report"] = cid
    events.append(round_no, "crime_reported", actor=filer, target=entry["accused"],
                  place="watch_house", text=f"{agents.name_of(filer)} reported a crime: "
                  f"{_describe(entry)}. Report #{cid}.", data={"complaint": cid})  # fmt: skip
    return cid


def on_round(round_no: int) -> int:
    """Note the witnesses of each new crime; officers who saw one report it. Returns how many
    crimes were noted."""
    first = world_state.get("witness_seen") is None
    new = [e for e in events.after(world_state.get_int("witness_seen", 0), limit=5000)
           if not first or e["round"] >= round_no - 1]  # fmt: skip
    found, cops = _load(), officers()
    for event in new:
        if event["actor"] not in agents.slugs() or not _is_crime(event):
            continue
        victim = event["data"].get("victim", event["target"])
        victim = victim if victim in agents.slugs() else None
        seen = {b.slug for b in bodies.at_place(event["place"] or "")
                if b.status == "awake" and b.slug != event["actor"]}  # fmt: skip
        if victim:
            seen.add(victim)
        entry = {"event": event["id"], "accused": event["actor"], "kind": event["kind"],
                 "place": event["place"], "round": event["round"], "victim": victim,
                 "witnesses": sorted(seen)}  # fmt: skip
        if seen & cops:
            report(entry, sorted(seen & cops)[0], round_no)
        found.append(entry)
    if new:
        world_state.set_value("witness_seen", new[-1]["id"])
    world_state.set_value("witnessed", json.dumps(found[-KEEP:]))
    return len(new)


def crimes_seen_by(slug: str, accused: str | None = None) -> list[dict]:
    """Crimes ``slug`` saw (or suffered) that nobody has reported yet."""
    return [e for e in _load() if slug in e["witnesses"] and not e.get("report")
            and (accused is None or e["accused"] == accused)]  # fmt: skip


def mark_reported(entry: dict, cid: int) -> None:
    found = _load()
    for e in found:
        if e["event"] == entry["event"]:
            e["report"] = cid
    world_state.set_value("witnessed", json.dumps(found))


def todo(slug: str) -> list[str]:
    seen = [e for e in crimes_seen_by(slug) if e["accused"] != slug][-2:]
    return [f"You saw {_describe(e)}. Report it to the constable or the watchman "
            "(report_crime), or at the Watch House, or nobody will be punished."
            for e in seen]  # fmt: skip
