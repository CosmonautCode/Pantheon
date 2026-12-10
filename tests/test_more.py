"""The rest of the plan: groups, event turns, appeals, recipes, world events, crimes,
pausing one villager, replay, per-villager models, belief accuracy, the Overseer's avatar."""

from __future__ import annotations

from app.agent.llm_service.functions import client as llm_client
from app.fleet.runtime_service import get_runtime_manager
from app.foundation.common_service import agents
from app.foundation.database_service.repositories import (
    bodies,
    events,
    groups,
    items,
    justice,
    observations,
    public,
    town,
)
from app.insight.analytics_service.functions import beliefs
from app.sim.narrator_service import get_narrator_manager
from app.sim.turn_service import get_turn_manager
from app.world.governance_service import get_governance_manager
from app.world.item_service import get_item_manager
from app.world.justice_service import get_justice_manager
from app.world.needs_service import get_needs_manager
from app.world.village_service import get_village_manager
from tests.fakes import call

END = [call("end_turn", mood="fine", intention="carry on")]


def _at(place: str, *slugs: str) -> None:
    for slug in slugs:
        bodies.update(slug, place=place)


async def _turn(world, slug: str, *steps, round_no: int = 4, kind: str = "regular"):
    world.script[slug] = [*[[s] for s in steps], END]
    return await get_turn_manager().run_turn(slug, kind, round_no)


async def test_a_group_chat_reaches_members_wherever_they_are(world):
    _at("cafe", "tilly", "moba")
    await _turn(world, "tilly", call("form_group", name="Bakers", purpose="bread for all"))
    await _turn(world, "tilly", call("invite_to_group", group_id=1, villager="Moba"))
    await _turn(world, "moba", call("join_group", group_id=1), kind="reaction")
    bodies.update("moba", place="farm")
    await _turn(world, "tilly", call("group_say", group_id=1, text="Oven is hot at six"))
    with agents.use("moba"):
        assert any("Oven is hot" in o["text"] for o in observations.recent(10))
    assert sorted(groups.members(1)) == ["moba", "tilly"]


async def test_an_event_gives_the_leader_and_guests_their_own_turns(world):
    _at("square", "cyrus", "rex")
    for b in bodies.all_bodies():
        if b.slug not in ("cyrus", "rex"):
            bodies.update(b.slug, status="asleep")
    eid = public.add_event("cyrus", "Debate", "square", 0)
    public.rsvp(eid, "rex")
    outcomes = await get_turn_manager().run_round()
    kinds = {(o.slug, o.kind) for o in outcomes}
    assert ("cyrus", "event_leader") in kinds and ("rex", "event_attendee") in kinds
    assert public.events_planned() == []


async def test_a_passed_appeal_overturns_a_ruling(world):
    get_governance_manager().set_vote_rules(mandatory=False)  # settle early
    _at("cafe", "silas", "bram")
    await _turn(world, "silas", call("shove", villager="Bram"), round_no=2)
    cid = justice.add_complaint("bram", "silas", "he shoved me", 2)
    await get_justice_manager().on_round(3)
    assert bodies.get("silas").credits == 15  # a €5 fine to the Treasury
    _at("town_hall", "silas")
    await _turn(world, "silas", call("appeal", complaint_id=cid, why="it was an accident"))
    pid = town.proposals("open")[0]["id"]
    for slug in (
        "mira",
        "jonas",
        "odette",
        "rex",
        "tilly",
        "kodi",
        "bram",
        "moba",
        "nell",
        "hugo",
        "agnes",
    ):
        town.cast_vote(pid, slug, "yes")
    get_governance_manager().settle(5)
    assert justice.get(cid)["status"] == "overturned"
    assert bodies.get("silas").credits == 20


async def test_a_recipe_voted_in_can_be_crafted(world):
    get_governance_manager().set_vote_rules(mandatory=False)  # settle early
    _at("town_hall", "kodi")
    await _turn(world, "kodi", call("submit_proposal", kind="recipe", text="Benches for all",
                                    tool="bench: 3 parts"))  # fmt: skip
    pid = town.proposals("open")[0]["id"]
    for slug in (
        "mira",
        "jonas",
        "odette",
        "rex",
        "tilly",
        "silas",
        "bram",
        "moba",
        "nell",
        "hugo",
        "agnes",
    ):
        town.cast_vote(pid, slug, "yes")
    get_governance_manager().settle(5)
    _at("workshop", "kodi")
    for _ in range(3):
        items.add("parts", "kodi")
    await _turn(world, "kodi", call("craft", recipe="bench"), round_no=5)
    assert get_item_manager().carried("kodi").get("bench") == 1


def test_sickness_spreads_and_a_shortage_shuts_the_market(world):
    _at("cafe", *agents.slugs())
    get_narrator_manager().world_event("sickness", "")
    for hour in range(1, 30):
        get_needs_manager().tick_all(hour)
    assert sum(1 for b in bodies.all_bodies() if b.sick) > 1
    get_narrator_manager().world_event("shortage", "")
    assert "market" in get_village_manager().closed_now()


async def test_breaking_in_is_judged_and_defending_halves_a_blow(world):
    bodies.update("moba", home_locked=True, place="park")
    _at("home_1", "rex")
    await _turn(world, "rex", call("break_in", house=16), round_no=2)  # Moba's house
    assert bodies.get("rex").place == "home_16"
    justice.add_complaint("moba", "rex", "someone broke in", 2)
    await get_justice_manager().on_round(3)
    assert bodies.get("rex").status == "detained"
    _at("cafe", "silas", "bram")
    await _turn(world, "silas", call("punch", villager="Bram"), round_no=6)
    await _turn(world, "bram", call("defend"), round_no=6, kind="reaction")
    assert bodies.get("bram").health == 94


async def test_a_paused_villager_gets_no_turns(world):
    get_runtime_manager().pause_agent("mira", True)
    outcomes = await get_turn_manager().run_round()
    assert all(o.slug != "mira" for o in outcomes) and outcomes


async def test_replay_rebuilds_where_everyone_was(world):
    await _turn(world, "jonas", call("go_to", place="farm"), round_no=0)
    get_village_manager().advance()
    then = {a["slug"]: a for a in get_village_manager().replay(0)["agents"]}
    assert then["jonas"]["place"] == "farm" and then["mira"]["place"] == "home_1"


async def test_a_villager_can_run_on_its_own_model(world, monkeypatch):
    asked: list = []
    original = llm_client.build_model
    monkeypatch.setattr(llm_client, "build_model", lambda m=None: (asked.append(m), original())[1])
    get_runtime_manager().update_agent("moba", model="other/model")
    await _turn(world, "moba", call("look_around"))
    assert asked[-1] == "other/model"


def test_belief_accuracy_tells_grounded_facts_from_rumours(world):
    events.append(1, "stole", actor="silas", target="bram", text="Silas stole 5 credits from Bram")
    for fact in ("Silas stole credits from Bram", "Odette poisoned the village well"):
        events.append(2, "told", actor="tilly", target="moba", text=fact, data={"fact": fact})
    found = beliefs.grounded(events.latest(50))
    assert found == {"facts_told": 2, "grounded": 1, "accuracy": 0.5}


async def test_reactions_offer_only_a_short_list_and_the_overseer_can_appear(world):
    _at("square", "mira")
    get_narrator_manager().appear("square", "Be kind to each other.")
    get_turn_manager().deliver()
    with agents.use("mira"):
        assert any("Be kind" in o["text"] for o in observations.unseen())
    await _turn(world, "mira", call("look_around"), kind="reaction")
    assert len(world.offered("mira")) < 30 and "submit_proposal" not in world.offered("mira")
