"""Laws with teeth (plan 14 E14). A law that bans an action (at a place, or everywhere) is
enforced: when anyone does it, the village files a complaint automatically with the event as
evidence, and the constable sees it. A killing is always a crime and is always charged."""

from __future__ import annotations

from app.foundation.common_service import agents
from app.foundation.database_service.repositories import events, justice, town, world_state

__all__ = ["ACTION_EVENTS", "VILLAGE", "broken", "on_round", "todo"]

VILLAGE = "village"  # the filer of automatic complaints
ACTION_EVENTS = {  # the action named in a law: the event kinds that show it was done
    "punch": ("punched",), "shove": ("shoved",), "steal": ("stole",), "insult": ("insulted",),
    "vandalise": ("vandalised",), "break_in": ("broke_in",), "attack": ("attacked", "killed"),
    "kill": ("killed",), "fight": ("punched", "shoved", "attacked"),
}  # fmt: skip


def _bans() -> list[dict]:
    """Village-wide bans: ``law`` proposals that named an action (and maybe a place)."""
    found = []
    for law in town.active_laws():
        tool = (law["data"].get("tool") or "").strip().lower()
        if law["kind"] == "law" and tool in ACTION_EVENTS:
            found.append({"kinds": ACTION_EVENTS[tool], "place": law["data"].get("place"),
                          "text": law["text"]})  # fmt: skip
    return found


def broken(event: dict) -> str | None:
    """The law ``event`` breaks, or ``None``."""
    if event["kind"] == "killed":
        return "Killing a villager"
    if event["kind"] == "broke_curfew":  # doc 34
        return "Breaking the curfew"
    for ban in _bans():
        if event["kind"] in ban["kinds"] and ban["place"] in (None, "", event["place"]):
            return ban["text"]
    return None


def on_round(round_no: int) -> int:
    """Charge every new law-breaking event. Returns how many complaints were filed."""
    first = world_state.get("enforced") is None  # a world from before: only charge new events
    new = [e for e in events.after(world_state.get_int("enforced", 0), limit=5000)
           if not first or e["round"] >= round_no - 1]  # fmt: skip
    filed = 0
    for event in new:
        law = broken(event) if event["actor"] in agents.slugs() else None
        if law:
            cid = justice.add_complaint(VILLAGE, event["actor"], f"Broke the law: {law} "
                                        f"(event #{event['id']})", round_no)  # fmt: skip
            events.append(
                round_no,
                "law_broken",
                actor="warden",
                place="watch_house",
                target=event["actor"],
                text=f"The village charges {agents.name_of(event['actor'])}: {law}. "
                f"Complaint #{cid}.",
                data={"reach": "village", "complaint": cid},
            )
            filed += 1
    if new:
        world_state.set_value("enforced", new[-1]["id"])
    return filed


def todo(slug: str) -> list[str]:
    constable = town.holder("constable") or next(
        (p.slug for p in agents.profiles() if "watch" in p.role), None
    )
    if slug != constable:
        return []
    open_ = [c for c in justice.complaints("open") if c["filer"] == VILLAGE]
    return [f"Law broken: complaint #{c['id']} against {agents.name_of(c['accused'])} "
            f"({c['what']}). The Warden rules soon; watch them." for c in open_[:3]]  # fmt: skip
