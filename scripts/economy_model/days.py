"""The model's morning (07:00) and night (23:00): the daily rules and the day's figures."""

from __future__ import annotations

from .ledger import TREASURY
from .report import gini
from .rules import SLOTS

__all__ = ["morning", "night"]

PRODUCERS = ("jonas", "rosa")


def morning(w, day: int) -> None:
    r, ledger = w.r, w.ledger
    living = w.living()
    for v in living:
        v.earned_yesterday, v.earned, v.shifts = v.earned, 0.0, 0
        v.employer = v.employer if _keeps_job(w, v) else ""
        w.slots[v.slug] = set(w.rng.sample(SLOTS, min(len(SLOTS), r.shifts_per_day)))
        ledger.flows["upkeep"] += ledger.pay(v.slug, TREASURY, r.upkeep)
    if r.basic_income:
        for v in living:
            ledger.pay(TREASURY, v.slug, r.basic_income)
    threshold, percent = r.wealth_tax
    if percent:
        for v in living:
            ledger.pay(v.slug, TREASURY, max(0.0, v.cash - threshold) * percent / 100)
    idle = [v for v in living if not v.employer and _idle(w, v, day)]
    if r.hire_hands and not r.state_jobs:
        _hire_hands(w, idle)
    if r.public_works:
        _public_works(w, [v for v in idle if not v.employer])


def _keeps_job(w, v) -> bool:
    """A job lasts while the employer can pay a day's wage (the Treasury: above its reserve).
    A shop owner back on its feet (€20) goes back to its shop."""
    if not v.employer or (v.job in ("producer", "kettle", "trader") and v.cash >= 20):
        return False
    if v.employer == TREASURY:
        pay = w.r.salary * w.r.shifts_per_day / 8
        reserve = 0 if w.r.state_jobs else w.r.reserve
        return w.ledger.balance(TREASURY) - reserve >= pay
    boss = w.v[v.employer]
    return boss.alive and boss.cash >= w.r.wage_guide * w.r.shifts_per_day / 8


def _idle(w, v, day: int) -> bool:
    """No paid work: no job, a finished contract, or no wage yesterday (an employer who
    could not pay, a Bank with no reserve). Owners live off their sales unless they are broke."""
    if v.job in ("producer", "kettle", "trader"):
        return v.cash < 5  # a broke owner takes a day job
    ended = v.job == "worker" and w.contract_days <= 0
    return v.job == "none" or ended or (day > 0 and v.earned_yesterday <= 0)


def _hire_hands(w, idle: list) -> None:
    """O8: a producer, or the cook, with demand and the cash for two days' wages hires idle
    villagers, up to ``hands_per_owner`` each."""
    kettle_short = sum(w.kettle.values()) < w.r.kettle_target
    stall_short = any(w.stall[k] < n for k, n in w.r.market_stock.items()
                      if k in ("apple", "vegetables", "fish"))  # fmt: skip
    for slug in (*PRODUCERS, "tilly"):
        boss = w.v[slug]
        demand = kettle_short or stall_short if slug != "tilly" else boss.cash > 6 * w.r.wage_guide
        for _ in range(w.r.hands_per_owner):
            day_wage = w.r.wage_guide * w.r.shifts_per_day / 8
            hands = sum(1 for v in w.v.values() if v.alive and v.employer == slug) + 1
            if boss.alive and idle and demand and boss.cash >= 2 * day_wage * hands:
                idle.pop(0).employer = slug


def _public_works(w, idle: list) -> None:
    """O5: above the reserve, the Treasury pays idle villagers to work the common field. Under
    state jobs the state employs everyone, reserve or not."""
    day_pay = w.r.salary * w.r.shifts_per_day / 8
    spare = w.ledger.balance(TREASURY) - (0 if w.r.state_jobs else w.r.reserve)
    spare -= day_pay * sum(1 for v in w.living() if v.employer == TREASURY)
    for v in idle:
        if spare < day_pay:
            return
        v.employer = TREASURY
        spare -= day_pay


def night(w, day: int) -> None:
    w.ledger.settle_tax()
    w.contract_days -= 1
    living = w.living()
    for v in living:
        v.poor_days = v.poor_days + 1 if v.cash < 5 else 0
        v.worst_poor_run = max(v.worst_poor_run, v.poor_days)
    shelf = sum(w.kettle.values())
    if shelf == 0 and w.kettle_empty_day is None:
        w.kettle_empty_day = day
    cash = {v.slug: v.cash for v in living}
    richest = max(cash, key=cash.get) if cash else ""
    flows = w.ledger.flows
    w.rows.append({
        "day": day, "living": len(living), "cash": round(sum(cash.values())),
        "gini": round(gini(list(cash.values())), 2), "treasury": round(w.ledger.balance(TREASURY)),
        "richest": richest, "richest_share": round(cash[richest] / max(1, sum(cash.values())), 2)
        if richest else 0, "kettle": shelf, "stall_food": sum(w.stall[k] for k in
        ("bread", "apple", "fish", "vegetables", "flour")), "meals": flows["meals"],
        "food_made": flows["food_made"], "imported": flows["food_imported"],
        "imports": round(flows["imports"]), "exports": round(flows["exports"]),
        "fullness": round(sum(v.fullness for v in living) / max(1, len(living))),
        "poor": sum(1 for v in living if v.cash < 5),
    })  # fmt: skip
