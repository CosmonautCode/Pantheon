"""Phase 0: settings, the registry, the current agent, and the migrations."""

from __future__ import annotations

import pytest

from app.fleet.registry_service import get_registry_manager
from app.foundation.common_service import agents, village_time
from app.foundation.database_service import get_database_manager
from app.foundation.database_service.models import Body
from app.foundation.database_service.repositories import bodies, observations


def test_settings_default_to_four_minutes_per_village_hour(settings):
    assert settings.SECONDS_PER_ROUND == 240
    assert settings.WORLD_PATH.name == "world.db"


def test_registry_seeds_the_eighteen_villagers_once(settings):
    registry = get_registry_manager()
    registry.open(settings.REGISTRY_PATH)
    registry.open(settings.REGISTRY_PATH)
    found = registry.agents()
    assert len(found) == 18
    shared = [16, 18]  # Crash lives with Moba, Finch with Kodi
    assert [a.home for a in found] == sorted([*range(1, 7), 8, *range(10, 17), 18, 19, *shared])
    assert found[0].name == "Mira Vance" and found[0].skills == {"medicine": 2}


def test_per_agent_state_fails_closed_without_an_agent():
    store = agents.PerAgent(lambda: 0)
    with pytest.raises(agents.NoAgentSelected):
        store.get()
    with agents.use("mira"):
        store.set(5)
    with agents.use("jonas"):
        assert store.get() == 0
    assert store.peek("mira") == 5


def test_world_and_agent_databases_migrate_once(settings):
    db = get_database_manager()
    assert db.open_world(settings.WORLD_PATH) == [
        "0001",
        "0002",
        "0003",
        "0004",
        "0005",
        "0006",
        "0007",
        "0008",
        "0009",
        "0010",
        "0011",
        "0012",
        "0013",
        "0014",
        "0015",
        "0016",
        "0017",
        "0018",
    ]
    assert db.open_world(settings.WORLD_PATH) == []
    bodies.insert(Body(slug="mira", name="Mira Vance", role="doctor", home=1, place="home_1"))
    assert bodies.add_stats("mira", health=50).health == 100
    with agents.use("mira"):
        assert db.open_agent(settings.agent_dir("mira") / "agent.db") == ["0001", "0002", "0003"]
        observations.add(0, "heard", "Jonas said hello")
        assert [o["text"] for o in observations.unseen()] == ["Jonas said hello"]


def test_village_time_starts_at_six_on_day_one():
    assert village_time.label(0) == "Day 1, 06:00"
    assert village_time.label(18) == "Day 2, 00:00"
    assert village_time.is_night(16) and not village_time.is_night(14)
    assert village_time.round_at(2, 6) == 24
