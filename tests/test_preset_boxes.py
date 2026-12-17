"""Doc 35 section 8: each government preset is a box in its own colour, with its facts."""

from __future__ import annotations

import re
from pathlib import Path

from app.world.governance_service.functions import presets

WEB = Path(__file__).resolve().parents[1] / "app" / "web" / "menu"
INK = "#d8e7ef"  # the menu's text colour


def _luminance(hex_colour: str) -> float:
    def channel(c: int) -> float:
        s = c / 255
        return s / 12.92 if s <= 0.03928 else ((s + 0.055) / 1.055) ** 2.4

    r, g, b = (int(hex_colour[i : i + 2], 16) for i in (1, 3, 5))
    return 0.2126 * channel(r) + 0.7152 * channel(g) + 0.0722 * channel(b)


def _contrast(a: str, b: str) -> float:
    high, low = sorted((_luminance(a), _luminance(b)), reverse=True)
    return (high + 0.05) / (low + 0.05)


def test_each_preset_has_a_tone_and_three_facts():
    found = presets.catalogue()["presets"]
    assert {p["tone"] for p in found.values()} == {
        "default", "democracy", "communism", "dictatorship",
    }  # fmt: skip
    assert all(len(p["facts"]) == 3 for p in found.values())
    assert found["default"]["facts"][2] == "No leader until one is elected"
    assert found["communism"]["facts"][:2] == ["No elections", "Tax 40%"]


def test_the_menu_ships_a_box_for_each_tone_with_its_emblem():
    css = (WEB / "menu.css").read_text("utf-8")
    emblems = (WEB / "preset_emblems.js").read_text("utf-8")
    html = (WEB / "menu.html").read_text("utf-8")
    for tone in ("democracy", "communism", "dictatorship"):
        assert f".preset-{tone} {{" in css and f"{tone}: svg(" in emblems
    assert html.index("preset_emblems.js") < html.index("setup_laws.js")


def test_the_text_on_each_tinted_box_is_easy_to_read():
    css = (WEB / "menu.css").read_text("utf-8")
    tone = r"\.preset-(?:democracy|communism|dictatorship)(?:\.on)?"
    tints = re.findall(tone + r" \{ background: (#[0-9a-f]{6})", css)
    assert len(tints) == 6
    assert all(_contrast(INK, tint) >= 4.5 for tint in tints)


def test_the_preset_boxes_have_no_glow_or_stripe():
    css = (WEB / "menu.css").read_text("utf-8")
    rules = "\n".join(line for line in css.splitlines() if "preset" in line)
    assert "box-shadow" not in rules and "border-left" not in rules
