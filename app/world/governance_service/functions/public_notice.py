"""The morning Treasury notice (plan 14 E20): the real public accounts, on the Square board
and in the paper, so villagers argue from facts and judge the governor on them."""

from __future__ import annotations

from app.foundation.common_service import agents, village_time
from app.foundation.database_service.repositories import events, town
from app.world.economy_service import get_economy_manager
from app.world.governance_service.functions import nation

__all__ = ["NOTICE_HOUR", "post", "treasury_notice"]

NOTICE_HOUR = 7
_MAYOR_ACTS = {"tax_set", "treasury_spent", "appointed", "job_posted", "council_appointed",
               "council_dissolved", "budget_proposed", "decree", "nation_renamed"}  # fmt: skip
_IN, _OUT = ("tax", "upkeep"), ("salary", "public job")


def _yesterday(round_no: int) -> list[dict]:
    day = village_time.day_of(round_no) - 1
    return [e for e in events.latest(1500) if village_time.day_of(e["round"]) == day]


def treasury_notice(round_no: int) -> str:
    economy, n = get_economy_manager(), nation.get()
    rules = economy.rules()
    governor = n.get("leader")
    acts = [e["text"] for e in _yesterday(round_no) if e["kind"] in _MAYOR_ACTS]
    bank = economy.bank_view()
    lines = [
        f"TREASURY NOTICE, {village_time.label(round_no)}",
        f"The Treasury holds €{economy.treasury()}. Wage tax {n.get('tax_rate', 0)}%, house "
        f"upkeep €{rules['upkeep']} a day, public salaries €{rules['salary']} a day.",
        f"The Bank holds €{bank['reserve']} in reserve, with €{bank['outstanding']} out on loan.",
        f"Regime: {n.get('regime', 'democracy')}. Governor: "
        f"{agents.name_of(governor) if governor else 'nobody'}.",
        "What the governor did yesterday: " + ("; ".join(acts) if acts else "nothing."),
    ]
    return "\n".join(lines)


def post(round_no: int) -> None:
    if village_time.hour_of(round_no) != NOTICE_HOUR:
        return
    text = treasury_notice(round_no)
    town.add_notice("clerk", text, round_no)
    events.append(round_no, "treasury_notice", actor="clerk", place="square",
                  text="The Clerk pinned the Treasury notice on the Square board.",
                  data={"reach": "village", "notice": text})  # fmt: skip
