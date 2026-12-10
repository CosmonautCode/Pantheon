"""Doc 23: the Terminal is now the Statue of Themis. Villagers pray to a higher power there,
the Overseer reads the prayers, the glimpses past the world stay, and the news is gone."""

from __future__ import annotations

from types import SimpleNamespace

from app.config import Settings
from app.foundation.database_service.repositories import bodies, events
from app.mind.social_service.functions import rules
from app.sim.narrator_service import get_narrator_manager
from app.sim.narrator_service.functions import statue
from app.sim.turn_service import get_turn_manager
from app.sim.turn_service.functions import perceive
from tests.fakes import call

END = [call("end_turn", mood="calm", intention="go home")]


async def test_a_villager_at_the_statue_can_pray_and_the_prayer_reaches_the_overseer_inbox(world):
    bodies.update("mira", place=statue.PLACE)
    world.script["mira"] = [[call("pray", words="Please keep Jonas well.")], END]
    await get_turn_manager().run_turn("mira", "regular", 0)
    offered = world.offered("mira")
    assert "pray" in offered and "look_beyond" in offered
    assert "ask_the_overseer" not in offered and "read_world_news" not in offered
    inbox = get_narrator_manager().inbox()
    assert inbox[0]["kind"] == "prayed" and inbox[0]["data"]["line"] == "Please keep Jonas well."
    assert "Themis" in inbox[0]["text"] and "Overseer" not in inbox[0]["text"]


async def test_look_beyond_still_shows_a_glimpse_at_the_statue(world):
    seen = []
    for round_no in range(40):
        run = SimpleNamespace(slug="mira", round=round_no, place=statue.PLACE, events=[])
        seen.append(await statue.look_beyond(SimpleNamespace(deps=run)))
    glimpses = [s for s in seen if s in statue._GLIMPSES]
    assert glimpses and "Only cold marble looks back." in seen
    assert [e["kind"] for e in events.latest(50, "glimpsed")] == ["glimpsed"] * len(glimpses)


def test_news_is_gone_from_the_statue():
    names = [d.name for d in get_narrator_manager().tools()]
    assert "read_world_news" not in names and "ask_the_overseer" not in names
    assert "NEWS_FEED_URL" not in Settings.model_fields


def test_the_rules_name_themis_and_never_the_overseer():
    text = rules.rules_text([])
    assert "Statue of Themis" in text
    for word in ("Overseer", "Terminal", "simulation"):
        assert word not in text


def test_a_whisper_to_a_sleeping_villager_is_heard_on_waking(world):
    bodies.update("mira", status="asleep")
    event_id = get_narrator_manager().overseer_message("mira", "Rest. Tomorrow will be kind.")
    event = events.get(event_id)
    assert [b.slug for b in perceive.witnesses(event, bodies.all_bodies())] == ["mira"]
    assert event["text"].startswith("A voice that is not your own speaks in your mind")
