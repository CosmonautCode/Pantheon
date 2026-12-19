"""What an experiment found: each figure of each world, and an honest word on the difference. With
few runs most differences are luck, so it says "unclear" unless the sides do not overlap at all."""

from __future__ import annotations

import statistics
from pathlib import Path
from typing import Any

from app.config import Settings
from app.fleet.lab_service.functions import store
from app.foundation.database_service.functions import peek

__all__ = ["FIGURES", "figures", "found", "verdict"]

ENOUGH = 3  # runs of each side before anything is said
FIGURES = {  # key: (name, what it means)
    "living": ("Still alive", "Villagers alive at the end"),
    "cash": ("Wealth", "Average cash of a villager at the end, €"),
    "gini": ("Gap between rich and poor", "0 is equal, 1 is one villager with everything"),
    "treasury": ("Treasury", "€ at the end"),
    "mood": ("Mood", "Average at the end, 0 to 100"),
    "trust": ("Trust", "Average between any two, 0 to 100"),
    "crimes": ("Crimes", "Over the whole run"),
    "laws": ("Laws in force", "At the end"),
    "refused": ("Refused actions", "% of everything villagers tried"),
}


def figures(world: Path) -> dict[str, float] | None:
    """The figures of one world, read from its save."""
    hours = peek.hours(world)
    if not hours:
        return None
    last = hours[-1]
    calls, refused = peek.actions(world.parent)
    cash = list(last.get("credits", {}).values())
    return {
        "living": last["living"], "cash": round(statistics.mean(cash)) if cash else 0,
        "gini": last["gini"], "treasury": last["treasury"], "mood": round(last["avg_mood"] or 0),
        "trust": round(last["avg_trust"] or 0),
        "crimes": sum(sum(h.get("crimes", {}).values()) for h in hours),
        "laws": peek.laws(world), "refused": round(100 * refused / calls) if calls else 0,
    }  # fmt: skip


def verdict(labels: list[str], sides: list[list[float]]) -> dict[str, Any]:
    """``sides``: the figure of every finished run, for each side."""
    if len(sides) < 2:
        return {"clear": False, "text": ""}
    if min(len(s) for s in sides) < ENOUGH:
        return {"clear": False, "text": f"Too few runs to say. It takes {ENOUGH} of each side."}
    order = sorted(range(len(sides)), key=lambda n: statistics.mean(sides[n]))
    low, high = order[0], order[-1]
    if max(sides[low]) >= min(sides[high]):
        return {"clear": False, "text": "Unclear: the runs overlap."}
    return {"clear": True, "text": f"{labels[high]} is higher than {labels[low]} in every run."}


def found(settings: Settings, lab_id: str) -> dict[str, Any]:
    """Every world of the experiment, its figures, and what can be said of each figure."""
    meta = store.meta(settings, lab_id)
    arms = meta["spec"]["arms"]
    labels, runs = [a["label"] for a in arms], []
    for path in store.jobs(settings, lab_id):
        job = store.read_job(path)
        world = settings.SIMS_DIR / (job["sim_id"] or "-") / "world.db"
        runs.append({**{k: job[k] for k in ("arm", "run", "sim_id", "round", "state", "error")},
                     "hours": 24 * job["days"],
                     "figures": figures(world) if job["state"] == "done" and world.is_file()
                     else None})  # fmt: skip
    rows = []
    for key, (name, about) in FIGURES.items():
        sides = [[r["figures"][key] for r in runs if r["arm"] == n and r["figures"]]
                 for n in range(len(arms))]  # fmt: skip
        rows.append({"key": key, "name": name, "about": about, "sides": sides,
                     **verdict(labels, sides)})  # fmt: skip
    return {**meta, "labels": labels, "runs": runs, "rows": rows}
