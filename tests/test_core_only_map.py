"""Doc 35 section 2a: a map needs only the core places (the Square, the Harbour, the Government
Hall, the Market, the Farm and houses). Everything else may be left out and built later."""

from __future__ import annotations

import pytest

from app.foundation.database_service.repositories import bodies
from app.mind.social_service.functions import rules
from app.world.disaster_service import get_disaster_manager
from app.world.map_service.functions import check, custom, map_common, places, tiles
from app.world.village_service import get_village_manager
from app.world.work_service.functions import routine

CORE = set(map_common.CORE_KEYS)


def _core_only():
    data = custom.to_data("lemnos")
    kept = {k: v for k, v in data.places.items() if k in CORE}
    return data.model_copy(update={"key": "core_only", "label": "Core only", "places": kept,
                                   "builtin": False})  # fmt: skip


@pytest.fixture
def core_map():
    before = places.current().key
    custom.register(_core_only())
    places.select("core_only")
    tiles.clear()
    yield
    custom.unregister("core_only")
    places.select(before)
    tiles.clear()


def test_a_map_with_only_the_core_places_has_no_missing_places():
    found = check.problems(_core_only())
    assert not [p for p in found if p.get("need")], found


def test_a_map_without_the_hall_is_still_a_draft():
    data = _core_only()
    data = data.model_copy(update={"places": {k: v for k, v in data.places.items()
                                              if k != "town_hall"}})  # fmt: skip
    assert custom.missing(data) == ["town_hall"]


def test_the_editor_marks_every_other_place_optional():
    kinds = {k["key"]: k["optional"] for k in custom.kinds()}
    assert not any(kinds[k] for k in CORE) and kinds["library"] and kinds["watch_house"]


def test_the_prompt_names_only_the_places_on_the_island():
    text = rules.places_text(frozenset(CORE))
    assert "The Market" in text and "The Library" not in text and "Watch House:" not in text


def test_a_villager_with_no_workplace_is_told_so(world, core_map):
    lines = routine.routine("odette", 3)  # the librarian
    assert lines and "no workplace on this island" in lines[0]


def test_detention_and_revival_fall_back_to_core_places(world, core_map):
    assert places.or_fallback("watch_house") == "town_hall"
    assert places.or_fallback("graveyard") == "square"
    assert places.or_fallback("market") == "market"


async def test_a_core_only_island_plays_its_rounds(world, core_map):
    village, disasters = get_village_manager(), get_disaster_manager()
    for body in bodies.all_bodies():
        bodies.update(body.slug, place="square")
    for r in range(1, 25):
        await village.on_round(r)
        await disasters.on_round(r)
    snap = village.snapshot()
    assert set(snap["place_states"]) >= CORE and "library" not in snap["place_states"]
