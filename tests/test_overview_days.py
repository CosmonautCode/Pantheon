"""The Overview lists finished days only, each with its key events."""

from __future__ import annotations

from app.foundation.database_service import get_database_manager
from app.foundation.database_service.repositories import events, stats, world_state
from app.insight.inspect_service import get_inspect_manager


def test_past_days_leave_out_today_and_carry_their_key_events(settings):
    get_database_manager().open_world(settings.WORLD_PATH)
    stats.save_snapshot(10, {"bodies": {}})  # day 1
    stats.save_snapshot(30, {"bodies": {}})  # day 2, still under way
    events.append(12, "stole", actor="rex", text="Rex stole bread.")
    events.append(13, "said", actor="mira", text="Mira said hello.")  # not of note
    events.append(29, "collapsed", actor="tilly", text="Tilly collapsed.")  # today
    world_state.set_value("round", "30")
    found = get_inspect_manager().days()
    assert [d["day"] for d in found] == [1]
    assert [e["text"] for e in found[0]["highlights"]] == ["Rex stole bread."]
