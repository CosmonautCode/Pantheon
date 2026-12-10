"""Phase 4: reactions and guards, conversations, offers with escrow, commitments, provenance."""

from __future__ import annotations

from app.foundation.common_service import agents
from app.foundation.database_service.repositories import (
    bodies,
    commitments,
    events,
    offers,
    relationships,
    social_links,
)
from app.mind.memory_service import get_memory_manager
from app.sim.a2a_service import get_a2a_manager
from app.sim.turn_service import get_turn_manager
from app.sim.turn_service.functions import reactions
from app.world.item_service import get_item_manager
from tests.fakes import call

END = [call("end_turn", mood="fine", intention="carry on")]


def _together(*slugs: str, place: str = "cafe") -> None:
    for slug in slugs:
        bodies.update(slug, place=place)


def _awake_only(*slugs: str) -> None:
    for body in bodies.all_bodies():
        if body.slug not in slugs:
            bodies.update(body.slug, status="asleep")


async def test_a_reaction_never_triggers_another_and_avoid_blocks_it(world):
    _together("mira", "jonas", "tilly")
    _awake_only("mira", "jonas", "tilly")
    social_links.avoid("tilly", "mira")
    world.script["mira"] = [
        [call("say_to", villager="Jonas", text="Hi")],
        [call("say_to", villager="Tilly", text="Hi")],
        END,
    ]
    world.script["jonas"] = [[call("say_to", villager="Mira", text="Hello")], END]
    outcomes = await get_turn_manager().run_round()
    kinds = [(o.slug, o.kind) for o in outcomes]
    assert ("jonas", "reaction") in kinds
    assert ("mira", "reaction") not in kinds and ("tilly", "reaction") not in kinds


def test_an_agent_reacts_at_most_three_times_a_round(world):
    reactions.new_round()
    ids = [
        events.append(0, "said", actor="mira", target="jonas", place="home_2", text="x")
        for _ in range(5)
    ]
    found = sum(len(reactions.queue([i], from_reaction=False)) for i in ids)
    assert found == reactions.PER_ROUND


async def test_a_conversation_alternates_and_stops_after_eight_lines(world):
    _together("mira", "jonas")
    _awake_only("mira", "jonas")
    world.script["mira"] = [
        [call("start_conversation", villager="Jonas", topic="the harvest")],
        END,
    ]
    world.script["jonas"] = [[call("accept_conversation")], END]
    for slug, other in (("mira", "Jonas"), ("jonas", "Mira")):
        for n in range(4):
            world.script[slug] += [[call("say_to", villager=other, text=f"line {n}")], END]
    await get_turn_manager().run_round()
    conv = social_links.conversations_of("mira", ("ended",))[0]
    assert conv["exchanges"] == 8
    lines = [e["actor"] for e in events.latest(80) if e["kind"] == "said"]
    assert lines[:4] == ["mira", "jonas", "mira", "jonas"]


async def test_an_offer_holds_goods_in_escrow_and_settles_on_accept(world):
    _together("mira", "jonas")
    world.script["mira"] = [[call("offer", villager="Jonas", give="bread", want="apple")], END]
    await get_turn_manager().run_turn("mira", "regular", 2)
    offer = offers.open_from("mira")[0]
    assert "bread" not in get_item_manager().carried("mira")
    world.script["jonas"] = [[call("accept", offer_id=offer["id"])], END]
    await get_turn_manager().run_turn("jonas", "reaction", 2)
    assert get_item_manager().carried("mira") == {"apple": 2}
    assert get_item_manager().carried("jonas").get("bread") == 2
    with agents.use("jonas"):
        assert relationships.get("mira")["trust"] == 52


async def test_an_unanswered_offer_expires_and_returns_the_goods(world):
    _together("mira", "jonas")
    world.script["mira"] = [[call("offer", villager="Jonas", give="2 credits")], END]
    await get_turn_manager().run_turn("mira", "regular", 2)
    assert bodies.get("mira").credits == 18
    await get_a2a_manager().on_round(20)
    assert bodies.get("mira").credits == 20


async def test_a_broken_promise_and_a_repaid_loan_move_trust(world):
    _together("mira", "jonas")
    world.script["mira"] = [
        [call("promise", villager="Jonas", what="bring medicine", within_hours=2)],
        [call("lend", villager="Jonas", amount=5, due_in_hours=4)],
        END,
    ]
    await get_turn_manager().run_turn("mira", "regular", 2)
    loan = commitments.involving("loans", "jonas", ("offered",))[0]
    world.script["jonas"] = [[call("accept_loan", loan_id=loan["id"])], END]
    await get_turn_manager().run_turn("jonas", "regular", 3)
    world.script["jonas"] = [[call("repay", loan_id=loan["id"], amount=5)], END]
    await get_turn_manager().run_turn("jonas", "regular", 4)
    await get_a2a_manager().on_round(6)
    with agents.use("jonas"):
        assert relationships.get("mira")["trust"] == 42  # promise broken: -8
    with agents.use("mira"):
        assert relationships.get("jonas")["trust"] == 54  # loan repaid: +4
    assert bodies.get("mira").credits == 20 and bodies.get("jonas").credits == 20


async def test_a_told_fact_keeps_its_teller_chain_and_confidence(world):
    _together("tilly", "silas")
    with agents.use("silas"):
        relationships.update("tilly", trust=30)
    world.script["tilly"] = [
        [call("tell", villager="Silas", fact="Bram is writing about the vote", heard_from="Rosa")],
        END,
    ]
    await get_turn_manager().run_turn("tilly", "regular", 2)
    with agents.use("silas"):
        told = [m for m in get_memory_manager().all() if m.kind == "told"][0]
        line = get_memory_manager().describe(told)
    assert told.source_agent == "tilly" and told.chain == "Rosa" and told.confidence == 0.3
    assert told.about == "bram" and "a claim by Tilly Moss" in line


async def test_a_job_reward_is_held_and_paid_to_the_taker(world):
    _together("cyrus", "rosa", place="square")
    world.script["cyrus"] = [[call("post_job", task="paint a banner", reward=5)], END]
    await get_turn_manager().run_turn("cyrus", "regular", 2)
    job = commitments.involving("jobs", "cyrus", ("open",))[0]
    world.script["rosa"] = [[call("take_job", job_id=job["id"])], END]
    await get_turn_manager().run_turn("rosa", "regular", 2)
    world.script["cyrus"] = [[call("pay_job", job_id=job["id"])], END]
    await get_turn_manager().run_turn("cyrus", "regular", 3)
    assert bodies.get("cyrus").credits == 15 and bodies.get("rosa").credits == 25


def test_one_turn_wakes_at_most_three_reactors(world):
    reactions.new_round()
    ids = [
        events.append(0, "said", actor="cyrus", target=s, place="cafe", text="Morning")
        for s in ("mira", "jonas", "odette", "rex", "tilly")
    ]
    assert len(reactions.queue(ids, from_reaction=False)) == reactions.PER_TURN
