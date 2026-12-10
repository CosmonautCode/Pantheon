"""Plan 14 batch C: shop prices (E10), sick days (E11), reputation (E19), notices and want
ads (E20), society health (E21) and grounding (E22)."""

from __future__ import annotations

from app.foundation.common_service import agents
from app.foundation.database_service.repositories import bodies, items, town, world_state
from app.insight.analytics_service import get_analytics_manager
from app.mind.memory_service import get_memory_manager
from app.mind.relationship_service import get_relationship_manager
from app.sim.a2a_service.functions import grounding, knowing
from app.sim.turn_service import get_turn_manager
from app.sim.turn_service.functions import extras, facts
from app.world.economy_service import get_economy_manager
from app.world.governance_service import get_governance_manager
from app.world.needs_service import get_needs_manager
from tests.fakes import call

END = [call("end_turn", mood="fine", intention="carry on")]


async def _turn(world, slug: str, *steps, round_no: int = 4) -> None:
    world.script[slug] = [*[[s] for s in steps], END]
    await get_turn_manager().run_turn(slug, "regular", round_no)


async def test_the_cafe_owner_sets_the_meal_price_within_limits(world):
    bodies.update("tilly", place="cafe")
    await _turn(world, "tilly", call("set_price", item="meal", price=5))
    assert get_economy_manager().shop_price("cafe", "meal", 3) == 5
    await _turn(world, "tilly", call("set_price", item="meal", price=50))
    assert get_economy_manager().shop_price("cafe", "meal", 3) == 5  # refused: over 3x
    bodies.update("silas", place="cafe")
    await _turn(world, "silas", call("set_price", item="meal", price=2))
    assert get_economy_manager().shop_price("cafe", "meal", 3) == 5  # not his shop


async def test_a_faint_starts_sick_leave_and_working_on_leave_costs_health(world):
    needs = get_needs_manager()
    needs.start_sick_leave("jonas", 4)
    assert any("Sick leave" in line for line in extras.todo("jonas"))
    bodies.update("jonas", place="farm", energy=80, health=80, mood=50)
    await _turn(world, "jonas", call("work"), round_no=5)
    assert bodies.get("jonas").health == 75 and bodies.get("jonas").mood <= 45


def test_standing_is_the_average_regard_of_everyone_else(world):
    rel = get_relationship_manager()
    base = rel.standing("rex")
    for viewer in ("mira", "jonas", "odette"):
        with agents.use(viewer):
            rel.apply("rex", -40, -60, kind="test", reason="test", round_no=1)
    world_state.set_value("round", 2)  # a new hour clears the cache
    assert rel.standing("rex") < base


async def test_the_treasury_notice_tells_the_real_balance_and_is_pinned_at_seven(world):
    world_state.set_value("treasury", 87)
    await get_governance_manager().on_round(1)
    notice = town.notices(1)[-1]["text"]
    assert "€87" in notice and "TREASURY NOTICE" in notice


async def test_a_want_ad_reaches_villagers_who_carry_the_item(world):
    bodies.update("nell", place="square")
    await _turn(world, "nell", call("post_want", text="Need fish, pay £4"))
    items.add("fish", "rosa")
    assert any("Need fish" in line for line in extras.todo("rosa"))
    assert not any("Need fish" in line for line in extras.todo("mira"))


def test_society_health_judges_nine_measures(world):
    rows = get_analytics_manager().society()
    assert len(rows) == 9 and {r["status"] for r in rows} <= {"green", "amber", "red"}


def test_speech_with_a_wrong_treasury_figure_or_invented_goods_is_corrected(world):
    world_state.set_value("treasury", 100)
    note = grounding.check("The Treasury holds £1,240. I need copper and pipe seals.")
    assert "€100" in note and "copper" in note and "seals" in note
    assert grounding.check("The Treasury holds £100.") == ""


def test_every_turn_states_the_real_treasury_and_the_things_that_exist(world):
    world_state.set_value("treasury", 64)
    text = facts.facts(bodies.get("hugo"))
    assert "€64" in text and "bread" in text and "no copper" in text


async def test_a_heard_treasury_figure_is_saved_as_unverified(world):
    confidence = await knowing.store_told("silas", "hugo", "The Treasury holds £1,240", 4, None)
    assert confidence <= knowing.UNVERIFIED
    with agents.use("silas"):
        assert any("unverified" in m.content for m in get_memory_manager().all())
