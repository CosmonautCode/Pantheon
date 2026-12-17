"""The story of a run (doc 34 section 3): fun figures for the ending popup, as cards.

Each figure is one query (``repositories/story.py``, the hourly snapshots, the status counts).
Once the world has ended, the result is kept in ``world_state["ending_stats"]``.
"""

from __future__ import annotations

import json
from collections import Counter
from typing import Any

from app.foundation.common_service import agents, village_time
from app.foundation.database_service.repositories import events, stats, story, town, world_state
from app.sim.turn_service import get_turn_manager

__all__ = ["ending", "run_stats"]

_TALK = ("said", "asked", "whispered", "told", "announced", "group_said")
_CRIMES = ("insulted", "shoved", "punched", "stole", "broke_in", "vandalised", "attacked",
           "killed")  # fmt: skip
_PEOPLE = ("died", "faded", "buried", "revived", "newcomer_arrived", "left_island", "ate",
           "election_result")  # fmt: skip


def _name(slug: str | None) -> str:
    return agents.name_of(slug) if slug else "nobody"


def _card(title: str, rows: list[tuple[str, Any]]) -> dict[str, Any]:
    return {"title": title, "rows": [[label, str(value)] for label, value in rows]}


def _people(kinds: Counter) -> dict[str, Any]:
    died = sorted(events.latest(1000, kind="died") + events.latest(200, kind="faded"),
                  key=lambda e: e["id"])  # fmt: skip
    causes = Counter(e["data"].get("why", "unknown") for e in died)
    marriages = len(json.loads(world_state.get("marriages") or "[]"))
    return _card("The people", [
        ("Died first", f"{_name(died[0]['actor'])}, day {village_time.day_of(died[0]['round'])}"
         if died else "nobody"),
        ("Lived longest", _name(died[-1]["actor"]) if died else "everyone is alive"),
        ("Deaths", ", ".join(f"{n} {why}" for why, n in causes.most_common()) or "none"),
        ("Burials", kinds["buried"]), ("Marriages", marriages),
        ("Revived by the Statue", kinds["revived"]), ("Newcomers", kinds["newcomer_arrived"]),
    ])  # fmt: skip


def _money(days: list[dict]) -> dict[str, Any]:
    peak = max(((c, s, d) for d in days for s, c in (d.get("credits") or {}).items()),
               default=(0, "", {}))  # fmt: skip
    in_hand = max((sum((d.get("credits") or {}).values()) for d in days), default=0)
    loans = stats.status_counts("loans")
    return _card("Money", [
        ("Richest at their peak", f"{_name(peak[1])}, €{peak[0]}" if peak[1] else "nobody"),
        ("Most cash in villagers' hands", f"€{in_hand}"),
        ("Treasury, start to end",
         f"€{days[0].get('treasury', 0)} to €{days[-1].get('treasury', 0)}" if days else "-"),
        ("Loans made", sum(loans.values())), ("Loans defaulted", loans.get("defaulted", 0)),
    ])  # fmt: skip


def _talk() -> dict[str, Any]:
    talkers = story.actors(_TALK)
    living = [s for s in agents.slugs() if not agents.is_player(s)]
    spoken = dict(talkers)
    quiet = min(living, key=lambda s: spoken.get(s, 0)) if living else None
    pair = story.talk_pair(_TALK)
    return _card("Talk", [
        ("Lines spoken", sum(spoken.values())),
        ("Chattiest", f"{_name(talkers[0][0])} ({talkers[0][1]} lines)" if talkers else "nobody"),
        ("Quietest", f"{_name(quiet)} ({spoken.get(quiet, 0)} lines)" if quiet else "nobody"),
        ("Most-talked pair", f"{_name(pair[0])} and {_name(pair[1])} ({pair[2]})" if pair
         else "nobody"),
    ])  # fmt: skip


def run_stats() -> dict[str, Any]:
    cached = world_state.get("ending_stats")
    if cached:
        return json.loads(cached)
    days, kinds = story.daily_snapshots(), story.count_kinds(_PEOPLE + _CRIMES)
    flows, (first, last) = story.flow_totals(), story.span()
    last_round = days[-1]["round"] if days else 0
    proposals = stats.status_counts("proposals")
    accused = story.top_accused()
    # An hour with nobody alive has no average: it is no day to compare, and 0 on the chart.
    fed = [d for d in days if d.get("avg_fullness") is not None]
    hungriest = min(fed, key=lambda d: d["avg_fullness"]) if fed else None
    found = {"cards": [
        _card("The run", [
            ("Days lived", village_time.day_of(last_round)),
            ("Real time played", f"{round((last - first) / 3_600_000, 1)} hours"),
            ("Model calls", (days[-1].get("model") or {}).get("calls", 0) if days else 0),
        ]),
        _people(kinds),
        _card("Food", [
            ("Meals and snacks eaten", kinds["ate"]), ("Food made", flows["made"]),
            ("Hungriest day", f"day {village_time.day_of(hungriest['round'])} (fullness "
             f"{round(hungriest['avg_fullness'])})" if hungriest else "-"),
        ]),
        _money(days),
        _talk(),
        _card("Government", [
            ("Proposals made", sum(proposals.values())), ("Passed", proposals.get("passed", 0)),
            ("Laws in force", story.laws_in_force()),
            ("Governor at the end", _name(town.holder("mayor"))),
            ("Elections", kinds["election_result"]),
        ]),
        _card("Trouble", [
            ("Crimes", ", ".join(f"{n} {k}" for k in _CRIMES if (n := kinds[k])) or "none"),
            ("Most charged", f"{_name(accused[0])} ({accused[1]} complaints)" if accused
             else "nobody"),
        ]),
    ], "charts": {
        "days": [village_time.day_of(d["round"]) for d in days],
        "living": [d.get("living", 0) for d in days],
        "fullness": [round(d.get("avg_fullness") or 0) for d in days],
        "cash": [sum((d.get("credits") or {}).values()) for d in days],
    }}  # fmt: skip
    if get_turn_manager().ending():
        world_state.set_value("ending_stats", json.dumps(found))
    return found


def ending() -> dict[str, Any]:
    """``{"ended": False}``, or the ending with its reason and the stats."""
    found = get_turn_manager().ending()
    if found is None:
        return {"ended": False}
    return {"ended": True, **found, "stats": run_stats()}
