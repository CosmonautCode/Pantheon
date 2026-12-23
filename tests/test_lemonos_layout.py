"""Doc 34 section 6: the built-in Lemonos keeps its layout, the user's "New Map Design" of
2026-12-19 (made in the map editor), with the user's change of 2026-12-23: the Farm moved to
open grass and made wide, and the Olive Grove taken away. The fixture is that map's places,
houses and roads; a later edit to the built-in map that moves them fails here."""

from __future__ import annotations

import json
from pathlib import Path

from app.world.map_service import get_map_manager

FIXTURE = Path(__file__).parent / "fixtures" / "lemonos_layout.json"


def test_the_built_in_lemonos_keeps_the_new_map_design():
    want = json.loads(FIXTURE.read_text(encoding="utf-8"))
    have = json.loads(get_map_manager().map_data("lemnos").model_dump_json())
    assert have["places"] == want["places"]
    assert have["homes"] == want["homes"]
    assert have["rows"] == want["rows"]  # the coast, the lakes and the roads
    for key in ("width", "height", "pier_dir", "pier_length", "tiles_per_minute"):
        assert have[key] == want[key], key
