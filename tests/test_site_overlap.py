"""Building sites never overlap (the user's report of 2026-12-18): two contracts opened in the
same hour were offered the same land and both foremen chose it."""

from __future__ import annotations

import pytest

from app.foundation.common_service.models.tools import Refused
from app.foundation.database_service.repositories import events
from app.world.construction_service.functions import contracts, overlap, place_add, sites
from app.world.governance_service.functions import laws
from app.world.map_service.functions import custom, places, tiles

KEY = "overlap-test"


@pytest.fixture
def own_map(world):
    before = places.current().key
    data = custom.to_data("lemnos").model_copy(update={"key": KEY, "builtin": False})
    custom.register(data)
    places.select(KEY)
    tiles.clear()
    yield data
    custom.unregister(KEY)
    places.select(before)
    tiles.clear()


def _open(kind: str) -> dict:
    laws.enact({"kind": "construction", "id": 1, "text": "Build it.",
                "details": {"build": kind, "villager": "kodi", "amount": 16}}, 3)  # fmt: skip
    return contracts.active()[-1]


def _overlap(a: dict, b: dict) -> bool:
    return not (a["x"] + a["w"] <= b["x"] or b["x"] + b["w"] <= a["x"]
                or a["y"] + a["h"] <= b["y"] or b["y"] + b["h"] <= a["y"])  # fmt: skip


def test_a_site_taken_since_it_was_offered_is_refused_and_fresh_sites_are_offered(own_map):
    fire, heli = _open("fire_station"), _open("helipad")
    assert _overlap(fire["sites"][0], heli["sites"][0])  # the same land was offered to both
    contracts.choose_site(fire["id"], 1, "kodi", 4)
    with pytest.raises(Refused, match="taken that land"):
        contracts.choose_site(heli["id"], 1, "kodi", 4)
    renewed = contracts.get(heli["id"])["sites"]
    assert renewed and all(sites.free(s) for s in renewed)
    chosen = contracts.choose_site(heli["id"], 1, "kodi", 5)["chosen"]
    assert not _overlap(chosen, contracts.get(fire["id"])["chosen"])


def test_offered_sites_are_renewed_when_another_site_takes_their_land(own_map):
    fire, heli = _open("fire_station"), _open("helipad")
    contracts.choose_site(fire["id"], 1, "kodi", 4)
    overlap.renew()
    assert all(sites.free(s) for s in contracts.get(heli["id"])["sites"])


def test_an_older_save_with_overlapping_sites_moves_the_later_one_once(own_map):
    fire, heli = _open("fire_station"), _open("helipad")
    fire_site = contracts.choose_site(fire["id"], 1, "kodi", 4)["chosen"]
    same = heli["sites"][0]  # as an older save did: placed over the fire station's site
    place_add.add_place(f"site_{heli['id']}", same["x"], same["y"], same["w"], same["h"])
    heli.update(status="building", site=f"site_{heli['id']}", chosen=same)
    contracts.put(heli)
    overlap.separate(6)
    moved = contracts.get(heli["id"])["chosen"]
    assert not _overlap(moved, contracts.get(fire["id"])["chosen"])
    assert any("overlapped another site" in e["text"] for e in events.latest(10, kind="site_moved"))
    for hour in (7, 8, 9):  # once moved, it stays: its own built tiles do not count against it
        overlap.separate(hour)
    assert contracts.get(heli["id"])["chosen"] == moved
    assert len(events.latest(20, kind="site_moved")) == 1
    overlap.separate(10)  # a site that never overlapped is never moved
    assert contracts.get(fire["id"])["chosen"] == fire_site
