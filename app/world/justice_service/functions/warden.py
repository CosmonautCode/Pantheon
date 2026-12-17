"""The Warden (doc 05 section 8): rules on complaints from the event log, which is the truth.

A complaint is ruled one hour after the suspect is arrested (doc 35: a report waits, status
``reported``, until an officer arrests the suspect). Upheld complaints
bring a fine to the Treasury, damages to the victim and detention (plan 14 E15); what the
guilty cannot pay becomes a debt. A complaint with nothing behind it in the log is dismissed
and goes on the filer's public record.
"""

from __future__ import annotations

import re

from app import defaults
from app.foundation.common_service import agents
from app.foundation.database_service.repositories import bodies, events, justice, town
from app.mind.relationship_service import get_relationship_manager
from app.world.economy_service import get_economy_manager
from app.world.justice_service.functions import enforcement
from app.world.map_service import get_map_manager

__all__ = ["LOOKBACK", "evidence", "overturn", "rule_due"]

_EVENT_ID = re.compile(r"\(event #(\d+)\)")
LOOKBACK = 48


def evidence(complaint: dict) -> list[dict]:
    """Crimes the log shows by the accused against the filer, close to the complaint. A report
    of a witnessed crime (doc 35) names its event: that event is the evidence."""
    found = _EVENT_ID.search(complaint["what"] or "")
    if found or complaint["filer"] == enforcement.VILLAGE:
        event = events.get(int(found.group(1))) if found else None
        return [event] if event and event["actor"] == complaint["accused"] else []
    return [
        e for e in events.latest(500)
        if e["actor"] == complaint["accused"] and e["kind"] in defaults.CRIMES
        and e["data"].get("victim", e["target"]) == complaint["filer"]
        and complaint["round"] - LOOKBACK <= e["round"] <= complaint["round"]
    ]  # fmt: skip


def _harsher(fine: int, detention: int) -> tuple[int, int]:
    """Doc 34: a punishment law multiplies fines and detention (the harshest one counts)."""
    laws = [law["data"] for law in town.laws_of("punishment")]
    if not laws:
        return fine, detention
    fines = max(int(d.get("fines", 1)) for d in laws)
    held = max(int(d.get("detention", 1)) for d in laws)
    return fine * fines, detention * held


def _penalise(complaint: dict, found: list[dict], round_no: int, paid: dict) -> str:
    accused = complaint["accused"]
    crimes = [e for e in found if e["kind"] in defaults.CRIMES]
    stolen = sum(int(e["data"].get("credits", 0)) for e in crimes if e["kind"] == "stole")
    fine = (
        sum(defaults.CRIMES[e["kind"]][0] for e in crimes) + stolen
    )  # theft: twice its value in all
    damages = sum(defaults.CRIMES[e["kind"]][2] for e in crimes) + stolen
    detention = max((defaults.CRIMES[e["kind"]][1] for e in crimes), default=0)
    fine, detention = _harsher(fine, detention)
    victim = next((e["data"].get("victim", e["target"]) for e in crimes
                   if e["data"].get("victim", e["target"]) in agents.slugs()), None)  # fmt: skip
    economy, parts = get_economy_manager(), []
    body = bodies.get(accused)
    cash = body.credits if body else 0
    to_victim = min(damages, cash) if victim else 0
    if to_victim:
        economy.transfer(accused, victim, to_victim, "Damages")
        parts.append(f"pays €{to_victim} damages to {agents.name_of(victim)}")
    to_treasury = min(fine, cash - to_victim)
    if to_treasury:
        economy.spend(accused, to_treasury, "The fine")
        economy.treasury_add(to_treasury)
        parts.append(f"pays a €{to_treasury} fine")
    unpaid = fine + (damages if victim else 0) - to_victim - to_treasury
    if unpaid > 0:
        economy.add_debt(accused, unpaid)
        parts.append(f"owes €{unpaid} more")
    paid["owed"] = to_victim
    paid["fine"] = to_treasury
    paid["victim"] = victim
    if detention:
        bodies.update(accused, status="detained", status_until=round_no + detention,
                      place=get_map_manager().or_fallback("watch_house"))  # fmt: skip
        parts.append(f"is detained for {detention} hours")
    return " and ".join(parts) or "is warned"


def _rule(complaint: dict, round_no: int) -> None:
    found = evidence(complaint)
    paid: dict = {"owed": 0}
    accused = agents.name_of(complaint["accused"])
    filer = "the village" if complaint["filer"] == enforcement.VILLAGE else (
        agents.name_of(complaint["filer"])
    )  # fmt: skip
    if found:
        what = ", ".join(sorted({e["kind"] for e in found}))
        penalty = _penalise(complaint, found, round_no, paid)
        ruling = f"Upheld: the record shows {accused} {what} {filer}. {accused} {penalty}."
        status = "upheld"
        if complaint["filer"] in agents.slugs():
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
                  "filer": paid.get("victim") or complaint["filer"], "owed": paid["owed"],
                  "fine": paid.get("fine", 0)},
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
    fine = ruling["data"].get("fine", 0)
    if fine and get_economy_manager().treasury() >= fine:
        get_economy_manager().treasury_add(-fine)
        get_economy_manager().earn(accused, fine)
    body = bodies.get(accused)
    if body and body.status == "detained":
        bodies.update(accused, status="awake", status_until=None)
    justice.set_status(complaint_id, "overturned")
    return f"The ruling on complaint #{complaint_id} is overturned."
