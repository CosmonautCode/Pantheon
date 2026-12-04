"""The village seen from the Desk: the trust matrix, the Town, the economy, the log export."""

from __future__ import annotations

import json
from collections.abc import Iterator
from typing import Any

from app.foundation.common_service import agents
from app.foundation.database_service.repositories import (
    bodies,
    commitments,
    events,
    justice,
    offers,
    public,
    relationships,
    town,
    world_state,
)
from app.world.village_service import get_village_manager

__all__ = ["economy", "export_lines", "matrix", "town_view"]


def matrix() -> dict[str, Any]:
    """``cells[a][b]``: how ``a`` sees ``b`` (trust, feeling, level)."""
    slugs = agents.slugs()
    cells: dict[str, dict[str, dict]] = {}
    for slug in slugs:
        with agents.use(slug):
            rows = {r["other"]: r for r in relationships.all_rows()}
        cells[slug] = {
            o: {k: rows[o][k] for k in ("trust", "feeling", "level", "opinion")}
            for o in slugs if o in rows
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
    }  # fmt: skip


def economy() -> dict[str, Any]:
    loans = [loan for slug in agents.slugs()
             for loan in commitments.involving("loans", slug, ("offered", "open", "defaulted"))
             if loan["lender"] == slug]  # fmt: skip
    return {
        "credits": {b.slug: b.credits for b in bodies.all_bodies()},
        "treasury": world_state.get_int("treasury", 100),
        "price_factors": get_village_manager().price_factors(),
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
