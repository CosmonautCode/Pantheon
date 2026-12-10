"""Long runs: the event log grows to millions of rows, so the counts per kind are kept as
events are written, and the hot reads use an index instead of reading a whole table."""

from __future__ import annotations

from collections import Counter

from app.foundation.common_service import agents
from app.foundation.database_service import get_database_manager
from app.foundation.database_service.functions import agent_db, world_db
from app.foundation.database_service.repositories import events


def _plan(conn, sql: str, *args: object) -> str:
    rows = conn.execute(f"EXPLAIN QUERY PLAN {sql}", args).fetchall()
    return " | ".join(row["detail"] for row in rows)


def test_the_counts_per_kind_match_the_log_after_many_events(settings):
    get_database_manager().open_world(settings.WORLD_PATH)
    kinds = ["moved", "worked", "said", "ruling", "moved", "said", "moved"] * 30
    for i, kind in enumerate(kinds):
        events.append(i, kind, actor="mira", text=f"{kind} {i}")
    assert events.count_by_kind() == dict(Counter(kinds))


def test_a_migrated_log_starts_with_the_counts_of_its_old_events(settings):
    db = get_database_manager()
    db.open_world(settings.WORLD_PATH)
    with world_db.write() as conn:
        conn.execute("DROP TRIGGER events_counted")
        conn.execute("DELETE FROM event_counts")
        conn.execute("DELETE FROM schema_migrations WHERE version = '0011'")
        for index in ("events_kind", "promises_status", "loans_status", "jobs_status",
                      "letters_unread", "questions_open", "conversations_status",
                      "comments_proposal", "statements_complaint", "articles_round",
                      "village_events_status"):  # fmt: skip
            conn.execute(f"DROP INDEX {index}")
        conn.execute("DROP TABLE event_counts")
    for i in range(5):
        events.append(i, "worked", actor="mira")
    assert db.open_world(settings.WORLD_PATH) == ["0011"]
    events.append(6, "worked", actor="mira")
    assert events.count_by_kind() == {"worked": 6}


def test_reads_by_kind_round_person_and_status_use_an_index(settings):
    db = get_database_manager()
    db.open_world(settings.WORLD_PATH)
    with world_db.connect() as conn:
        by_kind = _plan(conn, "SELECT * FROM events WHERE kind = ? ORDER BY id DESC LIMIT 5", "x")
        letters = _plan(conn, "SELECT * FROM letters WHERE to_slug = ? AND read = 0", "mira")
        promises = _plan(conn, "SELECT * FROM promises WHERE status IN ('open')")
    with agents.use("mira"):
        db.open_agent(settings.agent_dir("mira") / "agent.db")
        with agent_db.connect() as conn:
            seen = _plan(conn, "SELECT * FROM observations WHERE round >= ?", 10)
            todo = _plan(conn, "SELECT * FROM todo WHERE done = 0 ORDER BY id")
            people = _plan(conn, "SELECT * FROM relationship_events WHERE other = ? "
                           "ORDER BY id DESC LIMIT 5", "jonas")  # fmt: skip
    for plan in (by_kind, letters, promises, seen, todo, people):
        assert "USING INDEX" in plan or "USING COVERING INDEX" in plan, plan
