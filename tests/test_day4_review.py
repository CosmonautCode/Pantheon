"""The day-4 run review: public jobs are paid by the repair and leave the board; a walk during a
turn brings the new place's tools; a crime is tried once and an officer may complain for the
victim; stolen goods go back at the arrest; the Clerk calls the vote; nobody starves for want
of money."""

from __future__ import annotations

from app.foundation.common_service import agents
from app.foundation.database_service.repositories import (
    bodies,
    commitments,
    events,
    items,
    justice,
    metric_flows,
    town,
    turns,
    world_state,
)
from app.sim.turn_service import get_turn_manager
from app.world.economy_service import get_economy_manager
from app.world.economy_service.functions import relief
from app.world.governance_service.functions import elections, public_jobs
from app.world.item_service.functions import catalogue, food_order, restock
from app.world.justice_service import get_justice_manager
from app.world.village_service import get_village_manager
from app.world.village_service.functions import market
from tests.fakes import call

END = [call("end_turn", mood="fine", intention="carry on")]
TEN = 4  # 10:00 on day one


async def _act(world, slug: str, *parts, round_no: int = TEN) -> list[dict]:
    world.script[slug] = [[p] for p in parts] + [END]
    outcome = await get_turn_manager().run_turn(slug, "regular", round_no)
    with agents.use(slug):
        return turns.calls_of(outcome.turn_id)


async def test_the_same_public_job_cannot_be_posted_twice(world):
    town.set_office("mayor", "cyrus", 0)
    from_town = get_economy_manager().treasury()
    calls = await _act(world, "cyrus", call("post_public_job", task="Repair the Market", pay=50),
                       call("post_public_job", task="repair the market.", pay=50))  # fmt: skip
    assert not calls[0]["refused"], calls[0]["result"]
    assert calls[1]["refused"] and "already on the board" in calls[1]["result"]
    assert get_economy_manager().treasury() == from_town - 50


async def test_repairing_a_place_pays_its_public_repair_job(world):
    job = commitments.add("jobs", poster=public_jobs.TREASURY, task="Repair the Market building",
                          reward=50, created_round=0)  # fmt: skip
    get_village_manager().change_condition("market", -40)
    items.add("construction_material", "rosa")
    bodies.update("rosa", place="market", credits=5)
    calls = await _act(world, "rosa", call("repair_place"))
    assert not calls[0]["refused"], calls[0]["result"]
    assert "public job" in calls[0]["result"]
    assert bodies.get("rosa").credits == 55
    assert commitments.get("jobs", job)["status"] == "paid"


def test_an_untaken_public_job_leaves_the_board_and_refunds_the_treasury(world):
    before = get_economy_manager().treasury()
    get_economy_manager().treasury_add(-20)
    job = commitments.add("jobs", poster=public_jobs.TREASURY, task="Weed the Park", reward=20,
                          created_round=0)  # fmt: skip
    public_jobs.expire(public_jobs.OPEN_HOURS - 1)
    assert commitments.get("jobs", job)["status"] == "open"
    public_jobs.expire(public_jobs.OPEN_HOURS)
    assert commitments.get("jobs", job)["status"] == "expired"
    assert get_economy_manager().treasury() == before


async def test_a_walk_during_a_turn_brings_the_new_places_tools(world):
    bodies.update("nell", place="square", credits=20)
    calls = await _act(world, "nell", call("go_to", place="the Kettle"), call("buy_meal"))
    assert not calls[0]["refused"], calls[0]["result"]
    assert "buy_meal" in calls[0]["result"]  # the move names the place's actions
    assert "left the place" not in calls[1]["result"]  # the Kettle's own tool ran
    offered = [sorted(t.name for t in info.function_tools) for s, info in world.seen if s == "nell"]
    assert "buy_meal" not in offered[0] and "buy_meal" in offered[-1]


def _theft(item: str = "") -> int:
    data = {"victim": "moba", "crime": True}
    if item:
        item_id = items.add(item, "vince")
        data.update(item=item, item_id=item_id)
    return events.append(10, "stole", actor="vince", place="market", public=False,
                         text="Vince stole from Moba.", data=data)  # fmt: skip


async def test_an_officers_complaint_naming_the_victim_is_upheld_once(world):
    _theft()
    bodies.update("rex", place="watch_house")
    calls = await _act(world, "rex", call("file_complaint", villager="Vince",
                                          what="stealing from Moba"), round_no=11)  # fmt: skip
    assert not calls[0]["refused"], calls[0]["result"]
    cid = justice.complaints("reported")[0]["id"]
    justice.set_status(cid, "open")
    await get_justice_manager().on_round(12)
    ruled = justice.get(cid)
    assert ruled["status"] == "upheld"
    assert "stole from Moba" in ruled["ruling"]
    calls = await _act(world, "rex", call("file_complaint", villager="Vince",
                                          what="he stole from Moba"), round_no=13)  # fmt: skip
    assert calls[0]["refused"] and "already ruled" in calls[0]["result"]


async def test_stolen_goods_the_suspect_carries_go_back_at_the_arrest(world):
    held = items.count("vince", "apple"), items.count("moba", "apple")
    _theft("apple")
    complaint = justice.add_complaint("moba", "vince", "Vince stole my apple", 11)
    justice.set_status(complaint, "reported")
    bodies.update("vince", place="park")
    bodies.update("rex", place="park")
    calls = await _act(world, "rex", call("arrest_suspect", villager="Vince"), round_no=12)
    assert not calls[0]["refused"], calls[0]["result"]
    assert "apple to Moba" in calls[0]["result"]
    assert items.count("vince", "apple") == held[0]  # the stolen apple left Vince
    assert items.count("moba", "apple") == held[1] + 1


def test_the_clerk_calls_the_vote_naming_the_candidates(world):
    elections.open_election(2, "there is no governor")
    found = elections.current()
    found["candidates"], found["votes"] = ["hugo"], {"hugo": "hugo"}
    elections._save(found)
    elections.on_round(6, "democracy")  # 12:00
    notice = [e["text"] for e in events.latest(20, "clerk_notice") if "calls everyone" in e["text"]]
    assert notice and "Hugo Fenn" in notice[0] and "1 of" in notice[0]


def test_a_hungry_villager_with_no_money_gets_a_loaf(world):
    bodies.update("vince", fullness=5, credits=0)
    bodies.update("silas", fullness=5, credits=40)
    before = get_economy_manager().treasury()
    assert relief.on_round(4) == []  # 10:00 is not a relief hour
    given = relief.on_round(3)  # 09:00
    assert "vince" in given and "silas" not in given
    assert items.count("vince", relief.LOAF) >= 1
    assert get_economy_manager().treasury() == before - relief.LOAF_COST * len(given)


def test_food_the_boat_brings_and_relief_bread_are_counted_as_food_coming_in(world):
    market.set_stock({"fish": 1})
    world_state.set_value("boat_until", 100)
    market.unload()
    bodies.update("silas", credits=60)
    brought = restock.standing_order(3)
    food = sum(n for kind, n in brought.items() if catalogue.is_food(kind))  # not flour
    assert metric_flows.for_round(3)["food_brought"] == food > 0
    bodies.update("vince", fullness=5, credits=0)
    given = relief.on_round(3)
    assert metric_flows.for_round(3)["food_bought"] == len(given) > 0


def test_the_boat_brings_food_enough_that_the_balance_is_not_below_zero(world):
    metric_flows.add(2, food_produced=5, food_consumed=17)  # the village is 12 short
    world_state.set_value("boat_until", 100)
    stall = sum(market.stock().get(k, 0) for k in food_order.KINDS)
    bodies.update("silas", credits=0)  # the trader cannot pay: the Treasury does
    before = get_economy_manager().treasury()
    brought = food_order.order(3)
    assert sum(brought.values()) == 12
    assert metric_flows.balance() == 0
    assert sum(market.stock().get(k, 0) for k in food_order.KINDS) == stall + 12
    assert get_economy_manager().treasury() < before
    assert food_order.order(4) == {}  # once a day
