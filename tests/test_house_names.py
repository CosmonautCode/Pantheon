"""A house is called after who lives there: "Kodi's House", "Kodi & Waffles House", or "Empty
House" (the user's rule of 2026-12-18). Villagers still find a house by its number."""

from __future__ import annotations

from app.foundation.database_service.repositories import bodies
from app.world.map_service import get_map_manager
from app.world.map_service.functions import house_names
from app.world.village_service import get_village_manager


def test_a_house_is_named_after_one_two_or_no_residents():
    assert house_names.label(["Kodi"]) == "Kodi's House"
    assert house_names.label(["Kodi", "Waffles"]) == "Kodi & Waffles House"
    assert house_names.label(["Finch", "Kodi", "Moba"]) == "Finch, Kodi & Moba House"
    assert house_names.label([]) == house_names.EMPTY == "Empty House"


def test_houses_follow_their_residents_when_someone_moves_in(world):
    village, maps = get_village_manager(), get_map_manager()
    mira = bodies.get("mira").home
    village.name_houses()
    assert maps.place(f"home_{mira}").name == "Mira's House"
    village.move_in("waffles", mira, 3)
    assert maps.place(f"home_{mira}").name in ("Mira & Waffles House", "Waffles & Mira House")
    empty = village.empty_houses()
    assert empty and maps.place(f"home_{empty[0]}").name == "Empty House"


def test_a_house_is_found_by_its_residents_name_or_its_number(world):
    get_village_manager().name_houses()
    maps, mira = get_map_manager(), bodies.get("mira").home
    for text in ("Mira's House", "miras house", "Mira's home", f"house {mira}"):
        assert maps.resolve(text) == f"home_{mira}", text
    empty = maps.resolve("the Empty House")  # one of the empty houses
    assert empty and int(empty.removeprefix("home_")) in get_village_manager().empty_houses()
