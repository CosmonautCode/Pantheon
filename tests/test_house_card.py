"""The house card (the user's design of 2026-12-18): hovering a house shows who lives there, who
is in now (asleep since when, or awake) and what they mean to do, and what is kept there."""

from __future__ import annotations

from app.foundation.database_service.repositories import bodies, events, items
from app.insight.inspect_service import get_inspect_manager


def test_a_house_card_names_the_household_who_is_in_and_what_is_kept(world):
    home = f"home_{bodies.get('kodi').home}"
    bodies.update("kodi", place=home, status="asleep", intention="sleep")
    events.append(16, "slept", actor="kodi", place=home, text="Kodi went to bed.")  # 22:00
    bodies.update("finch", place=home, status="awake", intention="a bowl of soup before bed")
    items.add("soup", "finch", held_in="home")
    items.add("soup", "finch", held_in="home")
    card = get_inspect_manager().place(home)
    assert {h["slug"] for h in card["household"]} == {"kodi", "finch"}
    assert all(h["colour"].startswith("#") for h in card["household"])
    people = {p["slug"]: p for p in card["people"]}
    assert people["kodi"]["status"] == "asleep" and people["kodi"]["since"] == "22:00"
    assert people["finch"]["intention"] == "a bowl of soup before bed"
    assert "since" not in people["finch"] and card["stored"]["soup"] == 2
