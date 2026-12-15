"""The model's verdicts: the Gini, the calibration checks and the pass mark of doc 34 step 4a."""

from __future__ import annotations

__all__ = ["calibration", "gini", "pass_mark", "summary"]


def gini(values: list[float]) -> float:
    found = sorted(max(0.0, x) for x in values)
    total = sum(found)
    if not found or total == 0:
        return 0.0
    weighted = sum((i + 1) * x for i, x in enumerate(found))
    return (2 * weighted) / (len(found) * total) - (len(found) + 1) / len(found)


def _deaths(world) -> list[int]:
    return sorted(v.died_day for v in world.v.values() if not v.alive)


def pass_mark(world) -> dict[str, bool]:
    """No deaths, a Gini under 0.5, the Treasury above €300 on the last day, and no villager
    under €5 for more than 2 days in a row."""
    last = world.rows[-1]
    return {
        "no_deaths": not _deaths(world),
        "gini_under_half": last["gini"] < 0.5,
        "treasury_over_300": last["treasury"] > 300,
        "nobody_poor_3_days": max(v.worst_poor_run for v in world.v.values()) <= 2,
    }


def calibration(world) -> dict[str, bool]:
    """The baseline must look like the real runs. The day-4 run: the first death on day 3 (Vince),
    the cook the richest by day 3, her shelf empty by day 3 to 4. The 24-hour run: everyone
    dead by day 10."""
    deaths = _deaths(world)
    day3 = world.rows[min(3, len(world.rows) - 1)]
    return {
        "first_death_day_3_to_5": bool(deaths) and 3 <= deaths[0] <= 5,
        "all_dead_by_day_12": len(deaths) == len(world.v) and deaths[-1] <= 12,
        "cook_richest_by_day_3": day3["richest"] == "tilly",
        "kettle_empty_day_2_to_5": world.kettle_empty_day is not None
        and 2 <= world.kettle_empty_day <= 5,
    }


def summary(world) -> dict:
    last, deaths = world.rows[-1], _deaths(world)
    return {
        "run": world.r.name, "deaths": len(deaths), "first_death": deaths[0] if deaths else "-",
        "gini": last["gini"], "treasury": last["treasury"], "cash": last["cash"],
        "fullness": last["fullness"], "poor_run": max(v.worst_poor_run for v in world.v.values()),
        "richest": f"{last['richest']} {int(last['richest_share'] * 100)}%",
        "imported": last["imported"], "net_trade": last["exports"] - last["imports"],
        "pass": all(pass_mark(world).values()),
    }  # fmt: skip
