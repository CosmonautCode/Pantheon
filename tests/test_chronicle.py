"""Plan 39, feature 16: the Chronicle tells the run from the log, the cards show the last days, and
a file the page made goes only where the user says."""

from __future__ import annotations

import base64

from fastapi.testclient import TestClient

from app.foundation.common_service import village_time
from app.foundation.database_service.repositories import bodies, events, world_state
from app.insight.analytics_service import get_analytics_manager
from app.main import build_host, create_app


def _day(day: int) -> None:
    at = village_time.round_at(day, 10)
    events.append(at, "stole", actor="vince", target="bram", place="market",
                  text=f"Vince stole €12 from Bram on day {day}.")  # fmt: skip
    events.append(at + 1, "said", actor="mira", target="rex", place="clinic",
                  text="Mira spoke to Rex.",
                  data={"line": "Somebody has to stop him, Rex."})  # fmt: skip
    world_state.set_value(f"summary:{day}", "- Vince stole again.")


def test_every_line_of_the_book_is_an_event_of_the_log(world):
    _day(1)
    _day(2)
    bodies.update("bram", status="dead", health=0)
    events.append(40, "died", actor="bram", place="home_8", text="Bram Holt has died.",
                  data={"why": "hunger"})  # fmt: skip
    book = get_analytics_manager().chronicle(village_time.round_at(3, 8))
    assert [c["day"] for c in book["chapters"]] == [1, 2]
    for chapter in book["chapters"]:
        for line in [*chapter["moments"], *chapter["quotes"]]:
            assert events.get(line["id"])["text"] == line["text"]
    assert book["chapters"][0]["quotes"][0]["line"] == "Somebody has to stop him, Rex."
    assert next(p for p in book["people"] if p["slug"] == "bram")["died"] == "Day 2, 22:00"
    assert next(p for p in book["people"] if p["slug"] == "mira")["died"] is None


def test_the_cards_hold_the_weightiest_moments_of_the_last_days_in_order(world):
    _day(1)
    for hour in range(12):
        events.append(village_time.round_at(5, 8) + hour, "insulted", actor="finch", place="square",
                      text=f"Finch called Cyrus a goose, take {hour}.")  # fmt: skip
    events.append(village_time.round_at(6, 9), "died", actor="agnes", place="square",
                  text="Agnes has died.")  # fmt: skip
    cards = get_analytics_manager().away(village_time.round_at(7, 8))
    assert len(cards) <= 8 and cards[-1]["kind"] == "died"
    assert [c["id"] for c in cards] == sorted(c["id"] for c in cards)
    assert not any("day 1" in c["text"] for c in cards)  # too long ago


def test_the_pages_get_the_book_the_cards_and_the_weights(world, settings):
    client = TestClient(create_app(settings, owns_world=False))
    assert client.get("/api/chronicle").json()["people"]
    away = client.get("/api/chronicle/away").json()
    assert away["weights"]["died"] > away["weights"]["said"]


def test_a_file_from_the_page_goes_where_the_user_chooses_and_nowhere_else(settings, tmp_path):
    asked, target = [], tmp_path / "mine.html"
    host = build_host(settings, push=print, ask_path=lambda name: asked.append(name) or str(target))
    content = base64.b64encode(b"<h1>A book</h1>").decode()
    assert host.save_file("../../evil/chronicle.html", content) == {"saved": str(target)}
    assert target.read_bytes() == b"<h1>A book</h1>" and asked == ["chronicle.html"]
    assert "detail" in host.save_file("x.html", "this is not base64!")
    cancelled = build_host(settings, push=print, ask_path=lambda name: None)
    assert cancelled.save_file("x.html", content) == {"saved": None}
