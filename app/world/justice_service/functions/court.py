"""Trials (plan 39, feature 7). A serious crime is not ruled on by the Warden alone: a trial is
booked at the Government Hall, where the accuser, the witnesses, the accused and a defender speak,
and five villagers decide. They know only what they heard and what they think of those two; what
really happened is in the log, and the Desk shows both. Under a dictatorship there is no jury.

State: ``world_state["trials"]`` {complaint id: event id}.
"""

from __future__ import annotations

import json

from app import defaults
from app.foundation.common_service import agents, seeded
from app.foundation.database_service.models import Body
from app.foundation.database_service.repositories import (
    bodies,
    events,
    justice,
    public,
    relationships,
    world_state,
)
from app.mind.relationship_service import get_relationship_manager
from app.world.gathering_service import get_gathering_manager
from app.world.justice_service.functions import record, warden, witness
from app.world.village_service import get_village_manager

__all__ = ["JURORS", "SERIOUS", "on_round", "rule_due", "verdict"]

SERIOUS = frozenset({"killed", "arson", "attacked", "blackmailed", "fraud"})
_LARGE = 20  # a theft of this much money is serious too
JURORS, _LEAST = 5, 3
_IN_LOVE = 60


def _trials() -> dict[str, int]:
    return json.loads(world_state.get("trials") or "{}")


def _save(found: dict[str, int]) -> None:
    world_state.set_value("trials", json.dumps(found))


def _first(slug: str) -> str:
    return agents.name_of(slug).split()[0]


def _serious(found: list[dict]) -> bool:
    return any(e["kind"] in SERIOUS or (
        e["kind"] == "stole" and int(e["data"].get("credits", 0)) >= _LARGE) for e in found)


def _feels(slug: str, other: str) -> dict:
    with agents.use(slug):
        return relationships.get(other) or {}


def _free(*but: str) -> list[str]:
    """Those who could be called to court."""
    return sorted(b.slug for b in bodies.living()
                  if b.slug not in but and b.status in ("awake", "asleep"))  # fmt: skip


def _jury(accused: str, cast: set[str], round_no: int) -> list[str]:
    """Drawn with the world's seed. Not those who take part, nor a lover of the accused."""
    able = [s for s in _free(*cast) if not agents.is_player(s)
            and (_feels(s, accused).get("romance") or 0) < _IN_LOVE]  # fmt: skip
    rng = seeded.rng(world_state.get_int("seed", 7), round_no, "jury", accused)
    return sorted(rng.sample(able, min(JURORS, len(able))))


def _accuser(complaint: dict, crime: dict, accused: str) -> str | None:
    living = set(_free(accused))
    victim = record.victim_of(crime)
    return next((s for s in (complaint["filer"], victim, *sorted(witness.officers()))
                 if s in living), None)  # fmt: skip


def _book(complaint: dict, found: list[dict], round_no: int) -> bool:
    """Call the court. False when there are too few people for one."""
    accused, crime = complaint["accused"], found[0]
    accuser = _accuser(complaint, crime, accused)
    if accuser is None:
        return False
    saw = [s for s in witness.saw(crime["id"]) if s in _free(accused, accuser)][:2]
    friends = sorted((-(_feels(s, accused).get("feeling") or 0), s)
                      for s in _free(accused, accuser, *saw))  # fmt: skip
    defender = friends[0][1] if friends and friends[0][0] <= -10 else None
    cast = {accused, accuser, *saw} | ({defender} if defender else set())
    jury = _jury(accused, cast, round_no)
    if len(jury) < _LEAST:
        return False
    charge = f"{_first(accused)} {record.deeds(found)}"
    words = {
        accuser: f"You bring the charge: {charge}. Say what happened",
        accused: f"You are accused: {charge}. Answer it: deny it, explain it or own up",
        **{s: f"You are a witness. Tell the court what you saw: {crime['text']}" for s in saw},
    }  # fmt: skip
    if defender:
        words[defender] = f"You defend {_first(accused)}. Say why the court should believe them"
    speakers = [*saw, *([defender] if defender else [])]
    event_id = get_gathering_manager().book(
        "trial", round_no, about=[accused], hosts=[accused], leader=accuser, guests=speakers,
        roles={"words": words, "brought": [accused], "jury": jury, "witnesses": saw,
               "complaint": complaint["id"]})  # fmt: skip
    if event_id is None:
        return False
    when = next(e["round"] for e in public.events_planned() if e["id"] == event_id)
    bodies.update(accused, status="detained", status_until=when + 1)
    justice.set_status(complaint["id"], "trial")
    _save(_trials() | {str(complaint["id"]): event_id})
    return True


def rule_due(round_no: int) -> int:
    """Cases whose suspect is arrested: a trial for a serious crime, else the Warden's ruling."""
    due = [c for c in justice.complaints("open") if c["round"] < round_no]
    decree = get_village_manager().government_style() == "dictatorship"
    for complaint in due:
        found, accused = record.evidence(complaint), bodies.get(complaint["accused"])
        alive = accused is not None and not accused.is_dead
        if defaults.JURY_TRIALS and alive and not decree and _serious(found) and (
            _book(complaint, found, round_no)
        ):
            continue
        warden.rule(complaint, round_no)
    return len(due)


def _guilty(juror: str, accused: str, accuser: str, heard: int, seed: int, cid: int) -> bool:
    """One juror's mind: how many saw it, what the two are known for, what they feel."""
    relations = get_relationship_manager()
    score = 0.36 + 0.17 * heard
    score -= 1.4 * relations.repute_tilt(juror, accused)
    score += relations.repute_tilt(juror, accuser)
    score -= (_feels(juror, accused).get("feeling") or 0) / 400
    return score + (seeded.rng(seed, cid, "juror", juror).random() - 0.5) * 0.24 > 0.5


def verdict(event: dict, there: list[Body], round_no: int) -> str:
    """The scene is over: the jury votes, and the Warden carries it out."""
    roles, complaint = event["roles"], justice.get(event["roles"]["complaint"])
    trials = _trials()
    trials.pop(str(roles["complaint"]), None)
    _save(trials)
    if complaint is None or complaint["status"] != "trial":
        return ""
    accused, here = complaint["accused"], {b.slug for b in there}
    heard = len(here & {event["leader"], *roles["witnesses"]})
    seed = world_state.get_int("seed", 7)
    votes = {j: _guilty(j, accused, event["leader"], heard, seed, complaint["id"])
             for j in roles["jury"]}  # fmt: skip
    yes = sum(votes.values())
    justice.set_status(complaint["id"], "open")
    found = record.evidence(complaint)
    count = f"The jury finds {_first(accused)} {{}} by {max(yes, len(votes) - yes)} to " \
            f"{min(yes, len(votes) - yes)}."  # fmt: skip
    data = {"complaint": complaint["id"], "votes": votes, "guilty": yes * 2 > len(votes),
            "guilty_in_truth": bool(found)}
    if yes * 2 > len(votes):
        text = count.format("guilty")
        warden.rule(complaint, round_no)
    else:
        text = count.format("not guilty")
        justice.rule(complaint["id"], "acquitted", f"{text} {_first(accused)} goes free.", round_no)
        record.mark_ruled(found)
        bodies.update(accused, status="awake", status_until=None)
    events.append(round_no, "verdict", actor="warden", target=accused, place=event["place"],
                  text=text, data={"reach": "village", "public_record": True, **data})  # fmt: skip
    return f" {text}"


def on_round(_round_no: int) -> None:
    """A trial that was called off (the accused died, the Hall burned) goes back to the Warden."""
    trials, planned = _trials(), {e["id"] for e in public.events_planned()}
    kept = {cid: eid for cid, eid in trials.items() if eid in planned}
    for cid in set(trials) - set(kept):
        justice.set_status(int(cid), "open")
    if len(kept) != len(trials):
        _save(kept)
