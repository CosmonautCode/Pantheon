"""Governance tables: ``proposals``, ``votes``, ``comments``, ``laws``, ``offices``, ``notices``."""

from __future__ import annotations

from app.foundation.database_service.functions import world_db
from app.foundation.database_service.repositories.rows import as_dicts, dumps, loads

__all__ = [
    "active_laws", "add_comment", "add_law", "add_notice", "add_proposal", "cast_vote",
    "comments_on", "end_law", "get_proposal", "holder", "laws_of", "notices", "offices",
    "proposals", "set_office", "set_proposal_status", "set_status", "votes_on",
]  # fmt: skip


def add_proposal(author: str, kind: str, text: str, details: dict, opened: int, closes: int) -> int:
    with world_db.write() as conn:
        cursor = conn.execute(
            "INSERT INTO proposals (author, kind, text, details, opened_round, closes_round) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (author, kind, text, dumps(details), opened, closes),
        )
    return int(cursor.lastrowid)


def _proposal(row: dict) -> dict:
    row["details"] = loads(row["details"], {})
    return row


def get_proposal(proposal_id: int) -> dict | None:
    with world_db.connect() as conn:
        row = conn.execute("SELECT * FROM proposals WHERE id = ?", (proposal_id,)).fetchone()
    return _proposal(dict(row)) if row else None


def proposals(status: str | None = None, limit: int = 50) -> list[dict]:
    sql, args = "SELECT * FROM proposals", ()
    if status:
        sql, args = sql + " WHERE status = ?", (status,)
    with world_db.connect() as conn:
        rows = conn.execute(f"{sql} ORDER BY id DESC LIMIT ?", (*args, limit)).fetchall()
    return [_proposal(r) for r in as_dicts(rows)]


def set_status(proposal_id: int, status: str) -> None:
    """Any status, from any (a request to the ruler, plan 39 fixes)."""
    with world_db.write() as conn:
        conn.execute("UPDATE proposals SET status = ? WHERE id = ?", (status, proposal_id))


def set_proposal_status(proposal_id: int, status: str) -> bool:
    with world_db.write() as conn:
        cursor = conn.execute(
            "UPDATE proposals SET status = ? WHERE id = ? AND status = 'open'",
            (status, proposal_id),
        )
    return cursor.rowcount > 0


def cast_vote(proposal_id: int, voter: str, choice: str) -> None:
    with world_db.write() as conn:
        conn.execute(
            "INSERT INTO votes (proposal_id, voter, choice) VALUES (?, ?, ?) "
            "ON CONFLICT(proposal_id, voter) DO UPDATE SET choice = excluded.choice",
            (proposal_id, voter, choice),
        )


def votes_on(proposal_id: int) -> dict[str, str]:
    with world_db.connect() as conn:
        rows = conn.execute(
            "SELECT voter, choice FROM votes WHERE proposal_id = ?", (proposal_id,)
        ).fetchall()
    return {r["voter"]: r["choice"] for r in rows}


def add_comment(proposal_id: int, author: str, text: str, round_no: int) -> None:
    with world_db.write() as conn:
        conn.execute(
            "INSERT INTO comments (proposal_id, author, text, round) VALUES (?, ?, ?, ?)",
            (proposal_id, author, text, round_no),
        )


def comments_on(proposal_id: int) -> list[dict]:
    with world_db.connect() as conn:
        rows = conn.execute(
            "SELECT * FROM comments WHERE proposal_id = ? ORDER BY id", (proposal_id,)
        ).fetchall()
    return as_dicts(rows)


def add_law(proposal_id: int | None, kind: str, text: str, data: dict, round_no: int) -> int:
    with world_db.write() as conn:
        cursor = conn.execute(
            "INSERT INTO laws (proposal_id, kind, text, data, round) VALUES (?, ?, ?, ?, ?)",
            (proposal_id, kind, text, dumps(data), round_no),
        )
    return int(cursor.lastrowid)


def active_laws() -> list[dict]:
    with world_db.connect() as conn:
        rows = conn.execute("SELECT * FROM laws WHERE active = 1 ORDER BY id").fetchall()
    found = as_dicts(rows)
    for row in found:
        row["data"] = loads(row["data"], {})
    return found


def laws_of(kind: str) -> list[dict]:
    """The laws in force of one kind (doc 34: each domain reads the kinds it enforces)."""
    return [law for law in active_laws() if law["kind"] == kind]


def end_law(law_id: int) -> bool:
    """A law is repealed. True when it was in force."""
    with world_db.write() as conn:
        cursor = conn.execute("UPDATE laws SET active = 0 WHERE id = ? AND active = 1", (law_id,))
    return cursor.rowcount > 0


def set_office(office: str, holder: str | None, round_no: int) -> None:
    with world_db.write() as conn:
        conn.execute(
            "INSERT INTO offices (office, holder, since_round) VALUES (?, ?, ?) ON CONFLICT"
            "(office) DO UPDATE SET holder = excluded.holder, since_round = excluded.since_round",
            (office, holder, round_no),
        )


def offices() -> dict[str, str | None]:
    with world_db.connect() as conn:
        rows = conn.execute("SELECT office, holder FROM offices").fetchall()
    return {r["office"]: r["holder"] for r in rows}


def holder(office: str) -> str | None:
    return offices().get(office)


def add_notice(author: str, text: str, round_no: int) -> int:
    with world_db.write() as conn:
        cursor = conn.execute(
            "INSERT INTO notices (author, text, round) VALUES (?, ?, ?)", (author, text, round_no)
        )
    return int(cursor.lastrowid)


def notices(limit: int = 10) -> list[dict]:
    with world_db.connect() as conn:
        rows = conn.execute("SELECT * FROM notices ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
    return as_dicts(rows)
