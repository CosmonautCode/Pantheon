"""Phase 0: settings, the registry, the current agent, and the migrations."""

from __future__ import annotations

import sqlite3
from contextlib import closing

import pytest

from app.fleet.registry_service import get_registry_manager
from app.foundation.common_service import agents, village_time
from app.foundation.database_service import get_database_manager
from app.foundation.database_service.functions import migrations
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
        "0019",
        "0020",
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


def test_a_save_is_copied_before_an_update_changes_its_database(tmp_path):
    """Plan 39, feature 20: an old save keeps a copy of itself from before the migration."""
    folder, db = tmp_path / "migrations", tmp_path / "world.db"
    folder.mkdir()
    (folder / "0001_first.sql").write_text("CREATE TABLE a (x INTEGER);", encoding="utf-8")
    migrations.apply(db, folder)
    assert not db.with_name("world.db.backup").exists()  # a new save has nothing to keep
    with closing(sqlite3.connect(db)) as conn, conn:
        conn.execute("INSERT INTO a VALUES (7)")
    (folder / "0002_second.sql").write_text("ALTER TABLE a ADD COLUMN y INTEGER;", encoding="utf-8")
    assert migrations.apply(db, folder) == ["0002"]
    with closing(sqlite3.connect(db.with_name("world.db.backup"))) as kept:
        assert kept.execute("SELECT x FROM a").fetchall() == [(7,)]
        assert [c[1] for c in kept.execute("PRAGMA table_info(a)")] == ["x"]
