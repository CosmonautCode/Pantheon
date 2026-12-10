"""The governor's desk (plan 14 E6): what the governor sees each turn, the 18:00 public report, and
the automatic recall vote when the Treasury goes bankrupt or the village stops trusting them."""

from __future__ import annotations

from app.foundation.common_service import agents, village_time
from app.foundation.database_service.repositories import bodies, events, town
from app.mind.relationship_service import get_relationship_manager
from app.world.economy_service import get_economy_manager
from app.world.governance_service.functions import budget, council, votes
from app.world.map_service import get_map_manager
from app.world.village_service import get_village_manager

__all__ = ["ACTS", "MAYOR_HOUR", "REPORT_HOUR", "RECALL_STANDING", "on_round", "todo"]

MAYOR_HOUR, REPORT_HOUR, RECALL_STANDING = 9, 18, 30
ACTS = {"tax_set", "treasury_spent", "appointed", "job_posted", "council_appointed",
        "council_dismissed", "council_dissolved", "council_item", "decree", "arrested",
        "nation_renamed"}  # fmt: skip


def _bill() -> int:
    rules = get_economy_manager().rules()
    return (int(rules["salary"]) * len(rules["public_jobs"]) + int(rules["mayor_salary"])
            + int(rules["councillor_salary"]) * len(council.members()))  # fmt: skip


def todo(slug: str, round_no: int) -> list[str]:
    if town.holder("mayor") != slug:
        return []
    economy = get_economy_manager()
    treasury, bill = economy.treasury(), _bill()
    living = bodies.living()
    broke = [b.first_name for b in living if b.credits < 5]
    down = [b.first_name for b in living if b.status == "unconscious"]
    village, maps = get_village_manager(), get_map_manager()
    worn = [p.name for p in maps.places() if p.kind != "home" and village.condition(p.key) < 50]
    lines = [
        f"GOVERNOR'S DESK: Treasury €{treasury}; salaries cost €{bill} a day, so it lasts "
        f"{treasury // max(1, bill)} days without tax. Broke: {', '.join(broke) or 'nobody'}. "
        f"Unconscious: {', '.join(down) or 'nobody'}. Run down: {', '.join(worn) or 'nothing'}.",
        "Your levers: set_tax, spend_treasury (aid), post_public_job (repairs), appoint, "
        "appoint_councillor. The Clerk reports what you did at 18:00.",
    ]
    if village_time.hour_of(round_no) == MAYOR_HOUR:
        lines.insert(0, "GOVERNOR'S HOUR: govern now, before anything else.")
    if council.members() and budget.is_monday(round_no) and not budget.current(round_no):
        lines.append("It is Monday: propose this week's budget to the council.")
    return lines


def _report(round_no: int, governor: str) -> None:
    day = village_time.day_of(round_no)
    acts = [e["text"] for e in events.latest(800) if e["kind"] in ACTS
            and e["actor"] == governor and village_time.day_of(e["round"]) == day]  # fmt: skip
    text = "; ".join(acts) if acts else f"{agents.name_of(governor)} took no action today."
    events.append(round_no, "mayor_report", actor="clerk", place="town_hall",
                  text=f"The Clerk's report on the governor today: {text}",
                  data={"reach": "village", "public_record": True})  # fmt: skip


def _recall_due(round_no: int, governor: str) -> str | None:
    if any(p["kind"] == "recall" for p in town.proposals("open")):
        return None
    unpaid = any(e["kind"] == "salary_unpaid" and e["round"] >= round_no - 24
                 for e in events.latest(200, kind="salary_unpaid"))  # fmt: skip
    if unpaid and get_economy_manager().treasury() <= 0:
        return "the Treasury is bankrupt and salaries went unpaid"
    if get_relationship_manager().standing(governor) < RECALL_STANDING:
        return "the village no longer trusts the governor"
    return None


def on_round(round_no: int, regime: str) -> None:
    governor = town.holder("mayor")
    if not governor or village_time.hour_of(round_no) != REPORT_HOUR:
        return
    _report(round_no, governor)
    why = _recall_due(round_no, governor) if regime == "democracy" else None
    if why:
        pid = votes.submit("clerk", "recall", f"Recall Governor {agents.name_of(governor)}: {why}.",
                           {"villager": governor}, round_no)  # fmt: skip
        events.append(round_no, "proposal_submitted", actor="clerk", place="town_hall",
                      text=f"The Clerk opens recall vote #{pid}: {why}.",
                      data={"reach": "village", "proposal": pid})  # fmt: skip
