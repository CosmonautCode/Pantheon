"""The fixes from the review of the outside changes, and the jobs for the four newcomers."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app import defaults
from app.config import get_settings
from app.fleet.runtime_service.functions import wiring
from app.foundation.database_service.repositories import (
    bodies,
    events,
    items,
    public,
    town,
    world_state,
)
from app.main import create_app, read_only_allows
from app.sim.turn_service import get_turn_manager
from app.sim.turn_service.functions import extras
from app.world.economy_service import get_economy_manager
from app.world.item_service import get_item_manager
from app.world.village_service import get_village_manager
from tests.fakes import call

END = [call("end_turn", mood="fine", intention="carry on")]


async def _turn(world, slug: str, *steps, round_no: int = 4) -> None:
    world.script[slug] = [*[[s] for s in steps], END]
    await get_turn_manager().run_turn(slug, "regular", round_no)


def test_the_read_only_server_allows_only_safe_reads():
    assert read_only_allows("GET", "/api/world") and read_only_allows("GET", "/api/agents/rex")
    assert not read_only_allows("POST", "/api/overseer/pause")
    for private in ("/api/overseer/inbox", "/api/overseer/sims", "/api/events/export",
                    "/api/agents/rex/turns/3"):  # fmt: skip
        assert not read_only_allows("GET", private)


def test_the_read_only_server_hides_how_a_villager_is_written(settings, fake, monkeypatch):
    monkeypatch.setattr("app.main.get_settings", lambda: settings)
    ro = settings.model_copy(update={"READ_ONLY": True})
    with TestClient(create_app(settings=ro, read_only=True)) as client:
        found = client.get("/api/agents/rex").json()
        assert "persona" not in found and "body" in found
        assert client.post("/api/overseer/pause").status_code == 403
        assert client.get("/api/overseer/inbox").status_code == 403
    get_settings.cache_clear()


def test_a_new_world_starts_with_the_defaults(world):
    economy = get_economy_manager()
    assert economy.treasury() == defaults.TREASURY_START
    assert town.holder("treasurer") is None or town.holder("treasurer") == "waffles"


async def test_public_roles_are_paid_and_the_mayor_with_them(world):
    town.set_office("mayor", "cyrus", 0)
    bodies.update("kodi", place="workshop", credits=0, energy=80)
    for r in (3, 4, 5, 7):  # four shifts: half of Kodi's £8
        await _turn(world, "kodi", call("work"), round_no=r)
    await wiring._economy_round(12)  # 18:00, payday
    assert bodies.get("kodi").credits == 4
    assert bodies.get("cyrus").credits >= 20 + 10


async def test_the_bank_pays_its_banker_and_performers_are_paid_at_events(world):
    bodies.update("hugo", place="bank", credits=0, energy=80)
    for r in (3, 4, 5, 7):
        await _turn(world, "hugo", call("work"), round_no=r)
    await wiring._economy_round(12)
    assert bodies.get("hugo").credits == 4  # half of the £8 banker's wage
    sunday_11 = 24 * 6 + 5  # day 7 is a Sunday; Remembrance runs 11:00 to 12:00
    bodies.update("pia", place="graveyard", credits=0)
    await wiring._economy_round(sunday_11)
    assert bodies.get("pia").credits == 5


async def test_readers_buy_the_morning_paper_from_the_press(world):
    public.save_newspaper(1, "News of the day.", 1)
    bodies.update("bram", credits=0)
    bodies.update("rex", place="square", credits=5)
    await _turn(world, "rex", call("read_newspaper"), round_no=2)
    await _turn(world, "rex", call("read_newspaper"), round_no=3)  # bought once a day
    assert bodies.get("rex").credits == 4 and bodies.get("bram").credits >= 1


async def test_finch_starts_hired_at_the_kettle_and_moba_gives_golf_lessons(world):
    assert any("hired at the cafe" in line for line in extras.todo("finch"))
    bodies.update("moba", place="park", credits=0)
    bodies.update("pia", place="park", credits=10)
    await _turn(world, "moba", call("give_golf_lesson", villager="Pia"))
    assert bodies.get("moba").credits >= 2 and bodies.get("pia").credits == 7


def test_producers_are_told_where_to_sell_and_the_cook_when_to_restock(world):
    for _ in range(4):
        items.add("apple", "jonas")
    assert any("Goods to sell" in line for line in extras.todo("jonas"))
    for item in items.held("tilly", "shop"):
        items.move(item["id"], None, "gone")
    assert any("shelf is low" in line for line in extras.todo("tilly"))
    assert world_state.get("contracts_seeded") == "1" and events.latest(1) is not None


async def test_the_kettle_and_market_start_stocked_for_nineteen(world):
    await get_item_manager().on_round(1)
    assert get_item_manager().place_stock("cafe")["stew"] == 18
    assert get_village_manager().market_stock()["bread"] >= 12


def test_a_quiet_shopkeeper_is_told_to_advertise(world):
    world_state.set_value("round", 10)  # 16:00, no sales yet today
    assert any("Trade is slow" in line for line in extras.todo("nell"))
