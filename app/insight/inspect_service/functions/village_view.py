"""The village seen from the Desk: the trust matrix, the Town, the economy, the log export."""

from __future__ import annotations

import json
from collections.abc import Iterator
from typing import Any

from app.foundation.common_service import agents, village_time
from app.foundation.database_service.repositories import (
    bodies,
    commitments,
    events,
    justice,
    offers,
    public,
    relationships,
    scripts,
    stats,
    town,
    world_state,
)
from app.world.economy_service import get_economy_manager
from app.world.governance_service import get_governance_manager
from app.world.item_service import get_item_manager
from app.world.map_service import get_map_manager
from app.world.needs_service import get_needs_manager
from app.world.village_service import get_village_manager
from app.world.work_service import get_work_manager

__all__ = ["days", "economy", "export_lines", "matrix", "timeline", "town_view"]


def matrix() -> dict[str, Any]:
    """``cells[a][b]``: how ``a`` sees ``b`` (trust, feeling, level)."""
    slugs = agents.slugs()
    cells: dict[str, dict[str, dict]] = {}
    for slug in slugs:
        with agents.use(slug):
            rows = {r["other"]: r for r in relationships.all_rows()}
        cells[slug] = {
            o: {k: rows[o].get(k) for k in ("trust", "feeling", "level", "opinion", "romance")}
            for o in slugs if o in rows and o != slug
        }  # fmt: skip
    return {"agents": [{"slug": p.slug, "name": p.name} for p in agents.profiles()],
            "cells": cells}  # fmt: skip


def town_view() -> dict[str, Any]:
    found = town.proposals(limit=40)
    for p in found:
        p["votes"] = town.votes_on(p["id"])
        p["comments"] = town.comments_on(p["id"])
    return {
        "proposals": found, "laws": town.active_laws(), "offices": town.offices(),
        "complaints": justice.complaints(limit=30), "notices": town.notices(15),
        "newspaper": public.newspaper(), "projects": public.projects(None),
        "events": public.events_planned(),
        "nation": get_governance_manager().nation(),
        "vote_rules": get_governance_manager().vote_rules(),
        "politics": get_governance_manager().politics(world_state.get_int("round", 0)),
        "sleep_rules": get_needs_manager().sleep_rules(),
        "watchman": _watchman(),
    }  # fmt: skip


def _watchman() -> str | None:
    """The living villager whose workplace is the Watch House (there is no watchman office)."""
    for slug, place in get_work_manager().workplaces().items():
        body = bodies.get(slug)
        if place == "watch_house" and body is not None and not body.is_dead:
            return slug
    return None


def _buildings() -> list[dict[str, Any]]:
    maps, village = get_map_manager(), get_village_manager()
    shut = village.closed_now()
    found = []
    for p in maps.places():
        if p.kind == "home":
            continue
        hours = maps.hours_of(p.key)
        found.append({"key": p.key, "name": p.name, "condition": village.condition(p.key),
                      "hours": list(hours) if hours else None, "closed": p.key in shut,
                      "closed_until": village.closed_until(p.key), "blurb": p.blurb})  # fmt: skip
    return found


def economy() -> dict[str, Any]:
    loans = [loan for slug in agents.slugs()
             for loan in commitments.involving("loans", slug, ("offered", "open", "defaulted"))
             if loan["lender"] == slug]  # fmt: skip
    return {
        "credits": {b.slug: b.credits for b in bodies.all_bodies()},
        "treasury": get_economy_manager().treasury(),
        "price_factors": get_village_manager().price_factors(),
        "market_stock": get_village_manager().market_stock(),
        "boat_manifest": get_village_manager().boat_manifest(),
        "catalogue": get_item_manager().catalogue(),
        "buildings": _buildings(),
        "rules": get_economy_manager().rules(),
        "money": get_economy_manager().money_supply()
        | get_economy_manager().trade_flows(world_state.get_int("round", 0)),
        "bank": get_economy_manager().bank_view(),
        "upkeep_debts": get_economy_manager().upkeep_debts(),
        "offers": [o for slug in agents.slugs() for o in offers.open_from(slug)],
        "loans": loans,
    }


def export_lines() -> Iterator[str]:
    """The whole event log as JSON lines."""
    last = 0
    while batch := events.after(last, 1000):
        for event in batch:
            yield json.dumps(event, ensure_ascii=False) + "\n"
        last = batch[-1]["id"]


def days() -> list[dict[str, Any]]:
    """One entry per finished village day, newest first: the summary, the key events and how
    each villager ended it. The day still under way is left out (the Overview shows it live)."""
    today = village_time.day_of(world_state.get_int("round", 0))
    by_day: dict[int, dict] = {}
    for snap in stats.snapshots(2000):
        day = village_time.day_of(snap["round"])
        if day < today:
            by_day[day] = snap  # the last snapshot of the day wins
    highlights: dict[int, list[dict]] = {}
    for e in _key_events():
        highlights.setdefault(village_time.day_of(e["round"]), []).append(e)
    return [{
        "day": day, "round": snap["round"], "time": village_time.label(snap["round"]),
        "summary": world_state.get(f"summary:{day}"), "bodies": snap.get("bodies", {}),
        "talk": snap.get("talk"), "sick": snap.get("sick"),
        "highlights": highlights.get(day, [])[-15:],
    } for day, snap in sorted(by_day.items(), reverse=True)]  # fmt: skip


_KEY = {
    "proposal_passed": "town", "proposal_rejected": "town", "ruling": "justice",
    "collapsed": "health", "faded": "health", "died": "health", "buried": "health",
    "project_done": "town", "event_held": "social",
    "boat_missed": "world", "punched": "crime", "stole": "crime", "broke_in": "crime",
    "attacked": "crime", "script_result": "overseer", "tax_set": "town", "appointed": "town",
    "price_change": "overseer", "weather_change": "overseer", "trader_stock": "overseer",
}  # fmt: skip


def _key_events() -> list[dict[str, Any]]:
    """The events worth remembering (crime, votes, health, the Overseer...), oldest first."""
    key = []
    for e in events.latest(5000):
        kind = _KEY.get(e["kind"]) or (
            "overseer" if e["kind"].startswith(("overseer_", "world_")) else None
        )
        if kind:
            key.append({"round": e["round"], "kind": e["kind"], "category": kind,
                        "text": e["text"]})  # fmt: skip
    return key


def timeline() -> dict[str, Any]:
    """Key events so far (from the log) and the scripted events, for the Timeline page."""
    return {"round": world_state.get_int("round", 0), "events": _key_events()[-400:],
            "scripts": scripts.all_scripts()}  # fmt: skip
