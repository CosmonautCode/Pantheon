"""Doc 34 section 6: the built-in Lemonos keeps the layout of the day-4 run (made in the map
editor, commit 2bf2c7d). The fixture is that run's places and houses; a later edit to the
built-in map that moves them fails here."""

from __future__ import annotations

import json
from pathlib import Path

from app.world.map_service import get_map_manager

FIXTURE = Path(__file__).parent / "fixtures" / "lemonos_layout.json"


def test_the_built_in_lemonos_keeps_the_day_four_layout():
    want = json.loads(FIXTURE.read_text(encoding="utf-8"))
    have = json.loads(get_map_manager().map_data("lemnos").model_dump_json())
    assert have["places"] == want["places"]
    assert have["homes"] == want["homes"]
    for key in ("width", "height", "pier_dir", "pier_length", "tiles_per_minute"):
        assert have[key] == want[key], key
