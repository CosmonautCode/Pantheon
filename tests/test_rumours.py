"""Plan 39, feature 4: stories about people start with who was there, travel in what villagers say,
and change what they are known for. Secrets stay with those who know them until too many do."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from app import defaults
from app.agent.tool_service import get_tool_manager
from app.foundation.common_service import agents
from app.foundation.common_service.models.tools import TurnRun
from app.foundation.common_service.text_budget import estimate_tokens
from app.foundation.database_service.repositories import (
    bodies,
    events,
    relationships,
    rumours,
    turns,
    world_state,
)
from app.mind.relationship_service import get_relationship_manager
from app.sim.rumour_service import get_rumour_manager
from app.sim.rumour_service.functions import sources, spread, tools
from app.sim.turn_service.functions import perceive, view
from app.world.item_service.functions import catalogue, tools_places
from app.world.justice_service.functions import witness

TEN = 4  # the round of 10:00 on day one


def _everyone_to(place: str) -> None:
    for body in bodies.living():
        bodies.update(body.slug, place=place)


async def _hour(round_no: int) -> None:
    """What the start of an hour does with the last one."""
    perceive.deliver_new()
    witness.on_round(round_no)
    world_state.set_value("round", round_no)
    await get_rumour_manager().on_round(round_no)


async def _begin() -> None:
    _everyone_to("square")
    await _hour(TEN)


def _steal(place: str = "library") -> int:
    return events.append(TEN, "stole", actor="vince", target="bram", place=place,
                         text="Vince stole a lantern from Bram.",
                         data={"crime": True, "victim": "bram"})  # fmt: skip


def _say(speaker: str, to: str, line: str, place: str, kind: str = "said") -> int:
    return events.append(TEN, kind, actor=speaker, target=to, place=place,
                         public=kind != "whispered", text=f'{speaker} to {to}: "{line}"',
                         data={"line": line})  # fmt: skip


def _knows(slug: str, word: str) -> dict | None:
    return next((s for s in rumours.known_by(slug) if word in s["text"]), None)


async def test_a_theft_seen_by_one_reaches_a_third_through_two_tellings(world):
    await _begin()
    for slug in ("vince", "bram", "tilly"):
        bodies.update(slug, place="library")
    _steal()
    await _hour(TEN + 1)
    assert _knows("tilly", "lantern")["told_by"] is None and _knows("rosa", "lantern") is None
    bodies.update("tilly", place="cafe")
    bodies.update("rosa", place="cafe")
    _say("tilly", "rosa", "Did you hear? Vince stole from poor Bram!", "cafe")
    await _hour(TEN + 2)
    bodies.update("rosa", place="port")
    bodies.update("hugo", place="port")
    _say("rosa", "hugo", "That Vince is a thief, watch your money.", "port")
    await _hour(TEN + 3)
    heard = _knows("hugo", "lantern")
    assert heard["told_by"] == "rosa" and 0 < heard["belief"] < 1
    words = [h["words"] for h in rumours.hops(heard["id"]) if h["from_slug"]]
    assert words == ["Did you hear? Vince stole from poor Bram!",
                     "That Vince is a thief, watch your money."]  # fmt: skip


async def test_hearing_it_hurts_the_thiefs_name_less_than_seeing_it(world):
    await _begin()
    bodies.update("vince", place="library")
    bodies.update("tilly", place="library")
    _steal()
    await _hour(TEN + 1)
    _say("tilly", "rosa", "Vince stole a lantern!", "square")
    bodies.update("tilly", place="square")
    await _hour(TEN + 2)
    relations = get_relationship_manager()
    saw = world and relations.repute_words("tilly", "vince")
    assert saw == "dishonest"
    village = relations.village_repute()["vince"]
    assert village["honest"] < 50 and village["peaceful"] == 50
    assert relations.standing("vince") == relations.all_standing()["vince"]


async def test_a_crime_nobody_saw_is_the_thiefs_secret_alone(world):
    await _begin()
    bodies.update("agnes", place="workshop")
    events.append(TEN, "stole", actor="agnes", target=None, place="workshop",
                  text="Agnes stole parts from the Workshop.", data={"crime": True})  # fmt: skip
    await _hour(TEN + 1)
    story = _knows("agnes", "parts")
    assert story["secret"] and rumours.learnt(story["id"]) == {"agnes"}
    told = {b.slug: " ".join(get_rumour_manager().todo(b.slug)) for b in bodies.living()}
    assert "parts" in told["agnes"]
    assert not [slug for slug, text in told.items() if slug != "agnes" and "parts" in text]


async def test_a_whisper_about_someone_is_known_to_two(world):
    await _begin()
    _say("vince", "agnes", "Tonight we rob Hugo at the Bank.", "square", "whispered")
    await _hour(TEN + 1)
    story = _knows("agnes", "rob Hugo")
    assert story["secret"] and story["about"] == "hugo"
    assert rumours.learnt(story["id"]) == {"vince", "agnes"}


async def test_a_secret_four_people_know_is_out_and_its_owner_is_told(world):
    await _begin()
    found = rumours.add("agnes", "Agnes stole parts from the Workshop.", "t", TEN, trait="honest",
                        sign=-1, weight=25, secret=True)  # fmt: skip
    rumours.add_hop(found, "tilly", TEN)
    _everyone_to("cafe")
    for slug in ("tilly", "rosa", "hugo", "nell"):
        bodies.update(slug, place="library")
    _say("tilly", "rosa", "Agnes stole parts, can you believe it?", "library")
    await _hour(TEN + 1)
    assert not rumours.get(found)["secret"]
    told = [e for e in events.latest(5) if e["kind"] == "secret_out"]
    assert told and told[0]["target"] == "agnes" and not told[0]["public"]


async def test_a_made_up_claim_travels_too_and_the_desk_knows_it_is_untrue(world):
    await _begin()
    _say("vince", "silas", "Rex takes bribes, everyone knows.", "square", "told")
    await _hour(TEN + 1)
    page = get_rumour_manager().page()
    story = next(s for s in page["stories"] if "bribes" in s["text"])
    assert story["truth"]["kind"] == "none" and story["about"] == "rex"
    assert (story["trait"], story["sign"]) == ("honest", -1)
    assert page["reputation"]["rex"]["honest"] < 50


async def test_everyday_talk_and_whispers_start_no_stories(world):
    await _begin()
    _say("tilly", "rosa", "Good morning Rosa, lovely weather for Jonas and his farm.", "square")
    _say("tilly", "rosa", "I recommend Cyrus for his clear platform.", "square", "whispered")
    await _hour(TEN + 1)
    assert rumours.latest() == []


@pytest.mark.parametrize(("to", "line"), [  # real lines from a 111-hour run, wrongly linked once
    ("hugo", "Hugo, thanks for being here. Do you have any news on the report? The audit matters."),
    ("rex", "I need to report a crime - I saw Vince Marlow steal from Hugo."),
])  # fmt: skip
async def test_talk_about_something_else_is_not_linked_to_a_story(world, to, line):
    await _begin()
    found = rumours.add("hugo", "Hugo did not keep a promise to Waffles: the audit report.", "t",
                        TEN, trait="honest", sign=-1, weight=12)  # fmt: skip
    rumours.add_hop(found, "waffles", TEN)
    _say("waffles", to, line, "square")
    await _hour(TEN + 1)
    assert rumours.learnt(found) == {"waffles"}


async def test_a_hidden_love_is_a_secret_but_a_known_couple_is_not(world):
    await _begin()
    for a, b in (("finch", "kodi"), ("kodi", "finch"), ("rosa", "jonas"), ("jonas", "rosa")):
        with agents.use(a):
            relationships.update(b, feeling=80, romance=70)
    await _hour(TEN + 1)
    texts = [s["text"] for s in rumours.latest()]
    assert texts == ["Jonas and Rosa are secretly seeing each other."]
    assert rumours.learnt(rumours.latest()[0]["id"]) >= {"rosa", "jonas"}


async def test_an_affair_is_dishonest_and_those_around_may_notice(world, monkeypatch):
    await _begin()
    monkeypatch.setattr(sources.seeded, "chance", lambda *a: True)
    bodies.update("finch", place="library")
    bodies.update("silas", place="library")
    bodies.update("odette", place="library")
    for a, b in (("finch", "silas"), ("silas", "finch")):
        with agents.use(a):
            relationships.update(b, feeling=80, romance=70)
    await _hour(TEN + 1)
    story = _knows("odette", "secretly")
    assert story["about"] == "finch" and "behind Kodi's back" in story["text"]
    assert (story["trait"], story["sign"]) == ("honest", -1)
    assert _knows("kodi", "secretly") is None


async def test_what_a_villager_reads_about_people_stays_short(world):
    await _begin()
    for n in range(8):
        found = rumours.add("vince", f"Vince did something long and quite terrible number {n} to "
                            "somebody in the middle of the night near the harbour.", f"t{n}", TEN,
                            trait="honest", sign=-1, weight=20)  # fmt: skip
        rumours.add_hop(found, "tilly", TEN)
    text = " ".join(get_rumour_manager().todo("tilly"))
    assert "Vince" in text and estimate_tokens(text) <= 90


async def test_an_old_story_is_not_talked_of_any_more(world):
    await _begin()
    found = rumours.add("vince", "Vince stole a lantern.", "t", TEN, trait="honest", sign=-1,
                        weight=25)  # fmt: skip
    rumours.add_hop(found, "tilly", TEN)
    world_state.set_value("round", TEN + spread.ALIVE + 1)
    assert get_rumour_manager().todo("tilly") == []
    await get_rumour_manager().on_round(TEN + spread.FORGET + 1)
    assert rumours.get(found) is None


# ---- what it is used for ---------------------------------------------------------------------
def _run(slug: str) -> TurnRun:
    with agents.use(slug):
        turn_id = turns.start(TEN, "regular")
    return TurnRun(slug=slug, round=TEN, turn_id=turn_id, kind="regular", calls_left=10,
                   minutes_left=60, place=bodies.get(slug).place)  # fmt: skip


async def _act(slug: str, name: str, **args: object) -> str:
    run, manager = _run(slug), get_tool_manager()
    with agents.use(slug):
        defn = {d.name: d for d in manager.defs_for(view.gates(run))}[name]
        return await manager.invoke(defn, SimpleNamespace(deps=run), args)


def _offered(slug: str) -> set[str]:
    with agents.use(slug):
        return {d.name for d in get_tool_manager().defs_for(view.gates(_run(slug)))}


async def _vince_knows_about_agnes() -> None:
    await _begin()
    world_state.set_value("round", TEN)
    found = rumours.add("agnes", "Agnes stole parts.", "t", TEN, trait="honest", sign=-1,
                        weight=25, secret=True)  # fmt: skip
    rumours.add_hop(found, "vince", TEN)


async def test_blackmail_is_a_crime_only_the_victim_knows_of_and_can_be_paid(world):
    await _vince_knows_about_agnes()
    bodies.update("agnes", credits=50)
    bodies.update("vince", credits=0)
    assert "blackmail" in _offered("vince") and "blackmail" not in _offered("rosa")
    result = await _act("vince", "blackmail", villager="Agnes", amount=30, hours=24)
    assert "€30" in result and "blackmailed" in defaults.CRIMES
    assert "answer_blackmail" in _offered("agnes")
    assert "Vince demands €30" in get_rumour_manager().todo("agnes")[0]
    await _hour(TEN + 1)
    assert witness.crimes_seen_by("agnes", "vince") and not witness.crimes_seen_by("rosa")
    await _act("agnes", "answer_blackmail", pay=True)
    assert (bodies.get("agnes").credits, bodies.get("vince").credits) == (20, 30)
    assert "answer_blackmail" not in _offered("agnes")


async def test_a_demand_nobody_answers_runs_out(world):
    await _vince_knows_about_agnes()
    await _act("vince", "blackmail", villager="Agnes", amount=30, hours=6)
    tools.on_round(TEN + 7)
    told = events.latest(1)[0]
    assert told["kind"] == "blackmail_ignored" and told["target"] == "vince"


async def test_confronting_someone_is_private(world):
    await _vince_knows_about_agnes()
    await _act("vince", "confront", villager="Agnes")
    event = events.latest(1)[0]
    assert event["kind"] == "confronted" and not event["public"]
    assert "parts" not in event["data"]["seen_as"]


@pytest.mark.parametrize(("sign", "worse"), [(-1, True), (1, False)])
async def test_a_name_moves_the_price_a_little_and_never_makes_a_profit(world, sign, worse):
    await _begin()
    chair = catalogue.Item("chair", "chair", 20) if not catalogue.get("chair") else (
        catalogue.get("chair"))  # fmt: skip
    rosa = bodies.get("rosa")
    before = tools_places.stall_price(chair, rosa, False)
    found = rumours.add("rosa", "x", "t", TEN, trait="honest", sign=sign, weight=50)
    rumours.add_hop(found, "silas", TEN)
    after = tools_places.stall_price(chair, rosa, False)
    assert (after > before) if worse else (after <= before)
    assert after <= round(before * 1.15) and after >= tools_places.stall_price(chair, rosa, True)
