"""Mancia is a sound island: every place stands on land, none overlap, every door can be
walked to from the Square, and the Harbour's pier reaches open water."""

from __future__ import annotations

from collections import deque

import pytest

from app.world.map_service.functions import custom, places, tiles


@pytest.fixture
def mancia():
    places.select("mancia")
    yield places.current()
    places.select("halden")


def _cells(place) -> set[tuple[int, int]]:
    return {(x, y) for x in range(place.x, place.x + place.w)
            for y in range(place.y, place.y + place.h)}  # fmt: skip


def test_every_place_stands_on_dry_land_without_overlap(mancia):
    taken: set[tuple[int, int]] = set()
    for place in mancia.places:
        cells = _cells(place)
        assert all(mancia.is_land(x, y) and not mancia.is_lake(x, y) for x, y in cells), place.key
        assert not cells & taken, place.key
        taken |= cells


def test_every_door_can_be_reached_from_the_square(mancia):
    start = places.PLACES["square"].door
    seen, todo = {start}, deque([start])
    while todo:
        x, y = todo.popleft()
        for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if (nx, ny) not in seen and tiles.walkable(nx, ny):
                seen.add((nx, ny))
                todo.append((nx, ny))
    unreachable = [p.key for p in mancia.places if p.door not in seen]
    assert unreachable == []


def test_the_harbour_pier_runs_out_over_the_bay(mancia):
    x, y = places.PLACES["port"].door
    grid = tiles.grid()
    pier = [grid[y + d][x] for d in range(1, mancia.pier_length + 2)]
    assert all(c == "W" for c in pier)
    assert grid[y + mancia.pier_length + 4][x] == "~"


def test_removed_places_are_not_registered_or_offered():
    removed = {"lockup", "agora", "lighthouse"}
    for spec in places.MAPS.values():
        assert not removed & {place.key for place in spec.places}
    assert not removed & {kind["key"] for kind in custom.kinds()}
