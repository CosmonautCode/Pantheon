"""The Warden (doc 05 section 8): rules on complaints from the event log, which is the truth.

A complaint is ruled one hour after it was filed (time for statements). Upheld complaints
bring fines, restitution or detention; a complaint with nothing behind it in the log is
dismissed and goes on the filer's public record.
"""

from __future__ import annotations

from app.foundation.common_service import agents
from app.foundation.database_service.repositories import bodies, events, justice
from app.mind.relationship_service import get_relationship_manager
from app.world.economy_service import get_economy_manager

__all__ = ["CRIMES", "LOOKBACK", "evidence", "overturn", "rule_due"]

CRIMES = {
    "insulted": (2, 0), "shoved": (4, 0), "punched": (5, 6), "stole": (0, 4),
    "broke_in": (3, 4), "vandalised": (5, 0), "attacked": (8, 10),
}  # fmt: skip
LOOKBACK = 48


def evidence(complaint: dict) -> list[dict]:
    """Crimes the log shows by the accused against the filer, close to the complaint."""
    return [
        e for e in events.latest(500)
        if e["actor"] == complaint["accused"] and e["kind"] in CRIMES
        and e["data"].get("victim", e["target"]) == complaint["filer"]
        and complaint["round"] - LOOKBACK <= e["round"] <= complaint["round"]
    ]  # fmt: skip


def _penalise(complaint: dict, found: list[dict], round_no: int, paid: dict) -> str:
    accused, filer = complaint["accused"], complaint["filer"]
    fine = sum(CRIMES[e["kind"]][0] for e in found)
    detention = max(CRIMES[e["kind"]][1] for e in found)
    stolen = sum(int(e["data"].get("credits", 0)) for e in found if e["kind"] == "stole")
    economy, parts = get_economy_manager(), []
    owed = min(fine + stolen, bodies.get(accused).credits if bodies.get(accused) else 0)
    if owed:
        economy.transfer(accused, filer, owed, "The fine")
        paid["owed"] = owed
        parts.append(f"pays £{owed} to {agents.name_of(filer)}")
    if detention:
        bodies.update(accused, status="detained", status_until=round_no + detention,
                      place="watch_house")  # fmt: skip
        parts.append(f"is detained for {detention} hours")
    return " and ".join(parts) or "is warned"


def _rule(complaint: dict, round_no: int) -> None:
    found = evidence(complaint)
    paid: dict = {"owed": 0}
    accused, filer = agents.name_of(complaint["accused"]), agents.name_of(complaint["filer"])
    if found:
        what = ", ".join(sorted({e["kind"] for e in found}))
        penalty = _penalise(complaint, found, round_no, paid)
        ruling = f"Upheld: the record shows {accused} {what} {filer}. {accused} {penalty}."
        status = "upheld"
        get_relationship_manager().apply_deed(
            complaint["accused"], complaint["filer"], "complaint_upheld", round_no=round_no,
            reason="their complaint against me was upheld",
        )  # fmt: skip
    else:
        ruling = f"Dismissed: nothing in the record supports {filer}'s complaint against {accused}."
        status = "dismissed"
    if justice.rule(complaint["id"], status, ruling, round_no):
        events.append(
            round_no, "ruling", actor="warden", target=complaint["accused"], place="watch_house",
            text=f"The Warden rules on complaint #{complaint['id']}: {ruling}",
            data={"reach": "village", "public_record": True, "complaint": complaint["id"],
                  "filer": complaint["filer"], "owed": paid["owed"]},
        )  # fmt: skip


def rule_due(round_no: int) -> int:
    due = [c for c in justice.complaints("open") if c["round"] < round_no]
    for complaint in due:
        _rule(complaint, round_no)
    return len(due)


def overturn(complaint_id: int, round_no: int) -> str:
    """An appeal passed: refund the fine, end any detention, and record it."""
    ruling = next((e for e in events.latest(500, "ruling")
                   if e["data"].get("complaint") == complaint_id), None)  # fmt: skip
    if ruling is None:
        return "There was no such ruling."
    accused, filer = ruling["target"], ruling["data"].get("filer")
    owed = ruling["data"].get("owed", 0)
    if owed and filer:
        back = min(owed, bodies.get(filer).credits if bodies.get(filer) else 0)
        if back:
            get_economy_manager().transfer(filer, accused, back, "The refund")
    body = bodies.get(accused)
    if body and body.status == "detained":
        bodies.update(accused, status="awake", status_until=None)
    justice.set_status(complaint_id, "overturned")
    return f"The ruling on complaint #{complaint_id} is overturned."
