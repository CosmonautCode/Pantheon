"""Staff wages (plan 37): staff are paid by their place's keeper at 18:00, like the hired, for
the share of an 8-shift day they worked, for as long as they stay. Under state jobs the
Treasury pays them instead (``economy_service`` payroll)."""

from __future__ import annotations

from app.foundation.common_service import agents
from app.foundation.common_service.models.tools import Refused
from app.foundation.database_service.repositories import events, town
from app.foundation.database_service.repositories import jobs as register
from app.world.work_service.functions import employment

__all__ = ["payday"]


def payday(round_no: int, pay, share_at) -> list[str]:
    """Pay every staff member their share of the day. Returns the names left unpaid."""
    if town.laws_of("state_jobs"):
        return []
    unpaid = []
    for slug, job in register.holders().items():
        keeper = register.keeper_of(job["place"])
        wage = int(job.get("wage") or 0)
        hired = employment.contract(slug, job["place"])  # a contract pays them already
        if job["post"] != register.STAFF or not keeper or not wage or hired:
            continue
        amount = round(wage * share_at(slug, round_no, job["place"]))
        if not amount:
            continue
        try:
            pay(keeper, slug, amount)
        except Refused:
            unpaid.append(agents.name_of(slug))
            events.append(round_no, "wage_unpaid", actor=keeper, target=slug, place=job["place"],
                          text=f"{agents.name_of(keeper)} could not pay "
                          f"{agents.name_of(slug)}'s wage of €{amount}.")  # fmt: skip
    return unpaid
