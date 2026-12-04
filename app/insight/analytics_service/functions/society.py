"""Society health (plan 14 E21): a few measures, each green, amber or red against a target,
so the Overseer sees trouble before it spreads."""

from __future__ import annotations

from typing import Any

from app.foundation.common_service import village_time
from app.foundation.database_service.repositories import bodies, events, town, world_state
from app.insight.analytics_service.functions.metrics import gini
from app.world.economy_service import get_economy_manager
from app.world.governance_service import get_governance_manager

__all__ = ["health"]


def _rate(value: float, good: float, bad: float) -> str:
    """Green at or past ``good``, red at or past ``bad`` (either direction)."""
    if good >= bad:
        return "green" if value >= good else ("red" if value <= bad else "amber")
    return "green" if value <= good else ("red" if value >= bad else "amber")


def _measure(name: str, value: Any, shown: str, status: str, about: str) -> dict:
    return {"name": name, "value": value, "shown": shown, "status": status, "about": about}


def health() -> list[dict]:
    economy = get_economy_manager()
    rules = economy.rules()
    living = [b for b in bodies.all_bodies() if b.status != "faded"]
    n = max(1, len(living))
    round_no = world_state.get_int("round", 0)
    asleep = sum(1 for b in living if b.status == "asleep") / n
    night = village_time.is_night(round_no)
    daily_cost = 2 * int(rules["meal"]) + int(rules["upkeep"])
    runway = sum(b.credits for b in living) / n / max(1, daily_cost)
    bill = int(rules["salary"]) * len(rules["public_jobs"]) + int(rules["mayor_salary"])
    t_runway = economy.treasury() / max(1, bill)
    debt = sum(x["amount"] - x["repaid"] for b in living for x in economy.bank_loans(b.slug))
    debt += sum(d["owed"] for d in economy.upkeep_debts().values())
    recent = town.proposals(limit=10)
    turnout = (
        (sum(len(town.votes_on(p["id"])) for p in recent) / (len(recent) * n)) if recent else 0
    )
    day = village_time.day_of(round_no)
    faints = sum(1 for e in events.latest(800) if e["kind"] in ("fainted", "collapsed")
                 and village_time.day_of(e["round"]) == day)  # fmt: skip
    saved = economy.bank_view()["savings"]
    wealth = gini([b.credits + saved.get(b.slug, 0) for b in living])
    regime = get_governance_manager().nation().get("regime", "democracy")
    trade = economy.trade_flows(round_no)
    balance = trade["exports"] - trade["imports"]
    return [
        _measure("Sleeping now", round(asleep, 2), f"{asleep:.0%}",
                 _rate(asleep, 0.6, 0.3) if night else "green",
                 "Share of villagers asleep (judged at night only)"),
        _measure("Cash runway", round(runway, 1), f"{runway:.1f} days", _rate(runway, 3, 1),
                 "Days the average villager can eat twice and pay upkeep on their cash"),
        _measure("Treasury runway", round(t_runway, 1), f"{t_runway:.1f} days",
                 _rate(t_runway, 3, 1), "Days the Treasury can pay salaries without new income"),
        _measure("Debt", debt, f"£{debt}", _rate(debt / n, 5, 20),
                 "Unpaid Bank loans and upkeep, in total"),
        _measure("Turnout", round(turnout, 2), f"{turnout:.0%}", _rate(turnout, 0.5, 0.2),
                 "Votes cast per proposal, as a share of the living (last 10 proposals)"),
        _measure("Faints today", faints, str(faints), _rate(faints, 1, 4),
                 "Faints and collapses since midnight"),
        _measure("Regime", regime, regime, "green" if regime == "democracy" else "red",
                 "Democracy, emergency rule or dictatorship"),
        _measure("Trade balance", balance, f"£{balance}", _rate(balance, 0, -30),
                 "Exports minus imports today: money coming into the island minus leaving it"),
        _measure("Inequality", round(wealth, 2), f"{wealth:.2f}", _rate(wealth, 0.3, 0.5),
                 "Gini of cash plus savings: 0 is equal, 1 is one person holds all"),
    ]  # fmt: skip
