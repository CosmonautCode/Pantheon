"""Public life: ``village_events``, ``rsvps``, ``projects``, ``articles``, ``newspapers``."""

from __future__ import annotations

from app.foundation.database_service.functions import world_db
from app.foundation.database_service.repositories.rows import as_dicts, dumps, loads

__all__ = [
    "add_article", "add_event", "add_project", "articles_since", "contribute", "events_at",
    "events_planned", "get_project", "members", "move_event", "newspaper", "projects", "rsvp",
    "rsvps", "save_newspaper", "set_event_status", "set_project_status", "add_reader",
]  # fmt: skip


def add_event(
    leader: str, title: str, place: str, round_no: int, *, scene: str = "event",
    roles: dict | None = None,
) -> int:  # fmt: skip
    """``scene``: what kind of occasion it is; ``roles``: whom it is for (plan 39)."""
    with world_db.write() as conn:
        cursor = conn.execute(
            "INSERT INTO village_events (leader, title, place, round, scene, roles) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (leader, title, place, round_no, scene, dumps(roles or {})),
        )
        conn.execute(
            "INSERT OR IGNORE INTO rsvps (event_id, slug) VALUES (?, ?)", (cursor.lastrowid, leader)
        )
    return int(cursor.lastrowid)


def events_planned() -> list[dict]:
    with world_db.connect() as conn:
        rows = conn.execute(
            "SELECT * FROM village_events WHERE status = 'planned' ORDER BY round, id"
        ).fetchall()
    return [{**row, "roles": loads(row["roles"], {})} for row in as_dicts(rows)]


def move_event(event_id: int, round_no: int) -> None:
    with world_db.write() as conn:
        conn.execute("UPDATE village_events SET round = ? WHERE id = ?", (round_no, event_id))


def events_at(round_no: int) -> list[dict]:
    return [e for e in events_planned() if e["round"] <= round_no]


def set_event_status(event_id: int, status: str) -> None:
    with world_db.write() as conn:
        conn.execute("UPDATE village_events SET status = ? WHERE id = ?", (status, event_id))


def rsvp(event_id: int, slug: str) -> None:
    with world_db.write() as conn:
        conn.execute("INSERT OR IGNORE INTO rsvps (event_id, slug) VALUES (?, ?)", (event_id, slug))


def rsvps(event_id: int) -> list[str]:
    with world_db.connect() as conn:
        rows = conn.execute("SELECT slug FROM rsvps WHERE event_id = ?", (event_id,)).fetchall()
    return [r["slug"] for r in rows]


def add_project(starter: str, name: str, goal: str, parts_needed: int, round_no: int) -> int:
    with world_db.write() as conn:
        cursor = conn.execute(
            "INSERT INTO projects (starter, name, goal, parts_needed, round) "
            "VALUES (?, ?, ?, ?, ?)",
            (starter, name, goal, parts_needed, round_no),
        )
    return int(cursor.lastrowid)


def get_project(project_id: int) -> dict | None:
    with world_db.connect() as conn:
        row = conn.execute("SELECT * FROM projects WHERE id = ?", (project_id,)).fetchone()
    return dict(row) if row else None


def projects(status: str | None = "open") -> list[dict]:
    sql, args = "SELECT * FROM projects", ()
    if status:
        sql, args = sql + " WHERE status = ?", (status,)
    with world_db.connect() as conn:
        return as_dicts(conn.execute(sql + " ORDER BY id", args).fetchall())


def contribute(project_id: int, slug: str, parts: int, hours: int) -> int:
    """Record a contribution. Returns the parts the project now has."""
    with world_db.write() as conn:
        conn.execute(
            "INSERT INTO project_members (project_id, slug, parts, hours) VALUES (?, ?, ?, ?) "
            "ON CONFLICT(project_id, slug) DO UPDATE SET parts = parts + excluded.parts, "
            "hours = hours + excluded.hours",
            (project_id, slug, parts, hours),
        )
        conn.execute(
            "UPDATE projects SET parts_have = parts_have + ? WHERE id = ?", (parts, project_id)
        )
        row = conn.execute("SELECT parts_have FROM projects WHERE id = ?", (project_id,)).fetchone()
    return int(row["parts_have"])


def members(project_id: int) -> list[dict]:
    with world_db.connect() as conn:
        rows = conn.execute(
            "SELECT * FROM project_members WHERE project_id = ?", (project_id,)
        ).fetchall()
    return as_dicts(rows)


def set_project_status(project_id: int, status: str) -> None:
    with world_db.write() as conn:
        conn.execute("UPDATE projects SET status = ? WHERE id = ?", (status, project_id))


def add_article(author: str, title: str, text: str, round_no: int) -> int:
    with world_db.write() as conn:
        cursor = conn.execute(
            "INSERT INTO articles (author, title, text, round) VALUES (?, ?, ?, ?)",
            (author, title, text, round_no),
        )
    return int(cursor.lastrowid)


def articles_since(round_no: int) -> list[dict]:
    with world_db.connect() as conn:
        rows = conn.execute(
            "SELECT * FROM articles WHERE round >= ? ORDER BY id", (round_no,)
        ).fetchall()
    found = as_dicts(rows)
    for row in found:
        row["readers"] = loads(row["readers"], [])
    return found


def add_reader(article_id: int, slug: str) -> bool:
    """Count a reader once. Returns True when they are new."""
    with world_db.write() as conn:
        row = conn.execute("SELECT readers FROM articles WHERE id = ?", (article_id,)).fetchone()
        readers = loads(row["readers"], []) if row else []
        if not row or slug in readers:
            return False
        conn.execute(
            "UPDATE articles SET readers = ? WHERE id = ?", (dumps([*readers, slug]), article_id)
        )
    return True


def save_newspaper(day: int, text: str, round_no: int) -> None:
    with world_db.write() as conn:
        conn.execute(
            "INSERT OR REPLACE INTO newspapers (day, text, round) VALUES (?, ?, ?)",
            (day, text, round_no),
        )


def newspaper(day: int | None = None) -> dict | None:
    sql = "SELECT * FROM newspapers" + (" WHERE day = ?" if day else "") + " ORDER BY day DESC"
    with world_db.connect() as conn:
        row = conn.execute(sql, (day,) if day else ()).fetchone()
    return dict(row) if row else None
