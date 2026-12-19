"""Doc 36: every skill level brings something, work teaches its skill slowly and study fast, and
villagers are told their skills and given a reason to learn."""

from __future__ import annotations

import pytest

from app import defaults
from app.foundation.common_service import agents
from app.foundation.common_service.models.tools import Refused, TurnRun
from app.foundation.database_service.repositories import (
    bodies,
    events,
    items,
    public,
    turns,
    world_state,
)
from app.sim.turn_service import get_turn_manager
from app.sim.turn_service.functions import view
from app.world.item_service.functions import catalogue, tools_places
from app.world.work_service import get_work_manager
from app.world.work_service.functions import learning, shift, skills
from tests.fakes import call

END = [call("end_turn", mood="fine", intention="carry on")]
TEN = 4  # 10:00 on day one


async def _act(world, slug: str, *parts, round_no: int = TEN) -> list[dict]:
    world.script[slug] = [list(parts), END]
    outcome = await get_turn_manager().run_turn(slug, "regular", round_no)
    with agents.use(slug):
        return turns.calls_of(outcome.turn_id)


def _work(slug: str, place: str, hours: int) -> None:
    for n in range(hours):
        events.append(TEN + n, "worked", actor=slug, place=place, text="A shift.")
        learning.on_round(TEN + n)


async def test_two_hours_of_study_teach_a_new_skill_and_say_what_it_brings(world):
    bodies.update("agnes", place="library", energy=90)
    first = await _act(world, "agnes", call("study_skill", skill="medicine"))
    assert "Hours of study left to level 1: 1" in first[0]["result"]
    second = await _act(world, "agnes", call("study_skill", skill="Medicine"), round_no=TEN + 1)
    assert "level 1" in second[0]["result"] and "treat the sick" in second[0]["result"]
    assert bodies.get("agnes").skill("medicine") == 1


def test_each_level_takes_more_practice_than_the_last(world):
    bodies.update("rosa", skills={})
    points = []
    for level in (1, 2, 3):
        n = 0
        while bodies.get("rosa").skill("crafting") < level:
            skills.practise("rosa", "crafting", 1)
            n += 1
        points.append(n)
    assert points == [4, 8, 12]
    with pytest.raises(Refused):
        skills.practise("rosa", "crafting", 1)


def test_daily_work_slowly_raises_the_skill_of_the_trade(world):
    learning.on_round(TEN - 1)
    bodies.update("finch", skills={})
    need = learning.DEEDS * defaults.SKILL_XP_PER_LEVEL
    _work("finch", "cafe", need - 1)
    assert bodies.get("finch").skill("cooking") == 0
    _work("finch", "cafe", 1)
    assert bodies.get("finch").skill("cooking") == 1
    told = events.latest(20, kind="skill_up")[-1]
    assert told["target"] == "finch" and "two portions" in told["text"]


def test_many_sales_in_an_hour_count_once(world):
    learning.on_round(TEN - 1)
    for _ in range(30):
        events.append(TEN, "sold", actor="rosa", place="market", text="Sold.")
    learning.on_round(TEN)
    assert bodies.get("rosa").skill("trading_done") == 1


def test_an_old_save_does_not_count_its_whole_past(world):
    for _ in range(40):
        events.append(TEN, "cooked", actor="rosa", place="home_15", text="Cooked.")
    learning.on_round(TEN)
    assert bodies.get("rosa").skill("cooking_done") == 0


@pytest.mark.parametrize(("level", "made"), [(0, 6), (1, 6), (2, 7), (3, 8)])
def test_farming_raises_what_a_farm_shift_makes(world, usual_yield, level, made):
    bodies.update("jonas", place="farm", energy=90, skills={"farming": level})
    _, found = shift.play("jonas", "farm", 3)
    assert f"You made {made} " in found["note"]


@pytest.mark.parametrize(("level", "least", "most"), [(0, 1, 1), (1, 2, 2), (2, 2, 3), (3, 3, 3)])
async def test_cooking_raises_the_portions(world, level, least, most):
    home = bodies.get("rosa").home_place
    bodies.update("rosa", place=home, skills={"cooking": level})
    items.add("flour", "rosa")
    before = len(items.held("rosa", "home"))
    await _act(world, "rosa", call("cook", dish="bread"))
    assert least <= len(items.held("rosa", "home")) - before <= most


@pytest.mark.parametrize(("level", "paid"), [(0, 1), (1, 2), (2, 2), (3, 3)])
async def test_readers_pay_more_for_better_writing(world, level, paid):
    bodies.update("bram", skills={"writing": level}, credits=0)
    bodies.update("rosa", place="press", credits=20)
    public.add_article("bram", "Fog", "A long quiet fog lay over the harbour all morning.", TEN)
    await _act(world, "rosa", call("read_newspaper"))
    assert 20 - bodies.get("rosa").credits == paid


async def test_a_master_trader_gets_more_from_the_boat(world):
    world_state.set_value("boat_until", TEN + 100)  # the boat is in, so the tool is offered
    got = []
    for level in (0, 3):
        bodies.update("kodi", place="port", credits=0, skills={"trading": level})
        items.add("chair", "kodi")
        await _act(world, "kodi", call("sell_to_boat", item="chair"))
        got.append(bodies.get("kodi").credits)
    assert got[1] > got[0] > 0


def test_nobody_profits_by_selling_goods_straight_back_to_the_stall(world):
    for level in range(4):
        bodies.update("hugo", skills={"trading": level})
        for kind in ("fish", "tea", "book", "bread"):
            item, me = catalogue.get(kind), bodies.get("hugo")
            buy, sell = (tools_places.stall_price(item, me, s) for s in (False, True))
            assert sell <= buy, (level, kind)


def test_a_villager_is_told_their_skills_on_their_own_turn(world):
    def seen(kind: str) -> str:
        with agents.use("rosa"):
            run = TurnRun(slug="rosa", round=TEN, turn_id=0, kind=kind, calls_left=5,
                          minutes_left=60, place="port")  # fmt: skip
            return view.where_text(run)

    assert "Your skills (0 to 3): farming 1, cooking 1." in seen("regular")
    assert "Your skills" not in seen("reaction")  # a short turn stays short


def test_two_villagers_are_asked_to_learn_medicine_when_no_doctor_is_left(world):
    def asked() -> list[str]:
        work = get_work_manager()
        return [b.slug for b in bodies.all_bodies()
                if "NO DOCTOR" in " ".join(work.routine(b.slug, TEN))]  # fmt: skip

    assert asked() == []
    bodies.update("mira", status="dead")
    assert len(asked()) == 2 and "mira" not in asked()
    bodies.update(asked()[0], skills={"medicine": 1})
    assert asked() == []


def test_a_free_evening_now_and_then_suggests_study_of_the_own_trade(world):
    nights = [get_work_manager().routine("jonas", 12 + 24 * day) for day in range(3)]  # 18:00
    hints = [t for lines in nights for t in lines if "A free evening" in t]
    assert len(hints) == 1 and "farming to level 3" in hints[0]
