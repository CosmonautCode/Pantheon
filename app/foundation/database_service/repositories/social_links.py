"""``letters``, ``questions``, ``conversations``, ``avoids`` and ``cooldowns``."""

from __future__ import annotations

from app.foundation.database_service.functions import world_db
from app.foundation.database_service.repositories.rows import as_dicts

__all__ = [
    "add_letter", "add_question", "answer_questions", "avoid", "avoids", "conversation",
    "cooldown_left", "open_questions", "set_cooldown", "start_conversation", "unavoid",
    "unread_letters", "mark_letters_read", "update_conversation", "conversations_of",
]  # fmt: skip


def add_letter(from_slug: str, to_slug: str, text: str, round_no: int) -> int:
    with world_db.write() as conn:
        cursor = conn.execute(
            "INSERT INTO letters (from_slug, to_slug, text, round) VALUES (?, ?, ?, ?)",
            (from_slug, to_slug, text, round_no),
        )
    return int(cursor.lastrowid)


def unread_letters(slug: str) -> list[dict]:
    with world_db.connect() as conn:
        rows = conn.execute(
            "SELECT * FROM letters WHERE to_slug = ? AND read = 0 ORDER BY id", (slug,)
        ).fetchall()
    return as_dicts(rows)


def mark_letters_read(slug: str) -> None:
    with world_db.write() as conn:
        conn.execute("UPDATE letters SET read = 1 WHERE to_slug = ?", (slug,))


def add_question(from_slug: str, to_slug: str, text: str, round_no: int) -> int:
    with world_db.write() as conn:
        cursor = conn.execute(
            "INSERT INTO questions (from_slug, to_slug, text, round) VALUES (?, ?, ?, ?)",
            (from_slug, to_slug, text, round_no),
        )
    return int(cursor.lastrowid)


def open_questions(to_slug: str) -> list[dict]:
    with world_db.connect() as conn:
        rows = conn.execute(
            "SELECT * FROM questions WHERE to_slug = ? AND answered = 0 ORDER BY id", (to_slug,)
        ).fetchall()
    return as_dicts(rows)


def answer_questions(to_slug: str, from_slug: str) -> None:
    """Speaking to someone answers their open questions to you."""
    with world_db.write() as conn:
        conn.execute(
            "UPDATE questions SET answered = 1 WHERE to_slug = ? AND from_slug = ?",
            (to_slug, from_slug),
        )


def avoid(slug: str, other: str) -> None:
    with world_db.write() as conn:
        conn.execute("INSERT OR IGNORE INTO avoids (slug, other) VALUES (?, ?)", (slug, other))


def unavoid(slug: str, other: str) -> None:
    with world_db.write() as conn:
        conn.execute("DELETE FROM avoids WHERE slug = ? AND other = ?", (slug, other))


def avoids(slug: str, other: str) -> bool:
    with world_db.connect() as conn:
        row = conn.execute(
            "SELECT 1 FROM avoids WHERE slug = ? AND other = ?", (slug, other)
        ).fetchone()
    return row is not None


def set_cooldown(actor: str, target: str, kind: str, until_round: int) -> None:
    with world_db.write() as conn:
        conn.execute(
            "INSERT INTO cooldowns (actor, target, kind, until_round) VALUES (?, ?, ?, ?) "
            "ON CONFLICT(actor, target, kind) DO UPDATE SET until_round = excluded.until_round",
            (actor, target, kind, until_round),
        )


def cooldown_left(actor: str, target: str, kind: str, round_no: int) -> int:
    with world_db.connect() as conn:
        row = conn.execute(
            "SELECT until_round FROM cooldowns WHERE actor = ? AND target = ? AND kind = ?",
            (actor, target, kind),
        ).fetchone()
    return max(0, row["until_round"] - round_no) if row else 0


def start_conversation(starter: str, partner: str, place: str, topic: str, round_no: int) -> int:
    with world_db.write() as conn:
        cursor = conn.execute(
            "INSERT INTO conversations (starter, partner, place, topic, started_round, "
            "next_speaker) VALUES (?, ?, ?, ?, ?, ?)",
            (starter, partner, place, topic, round_no, partner),
        )
    return int(cursor.lastrowid)


def conversation(conversation_id: int) -> dict | None:
    with world_db.connect() as conn:
        row = conn.execute(
            "SELECT * FROM conversations WHERE id = ?", (conversation_id,)
        ).fetchone()
    return dict(row) if row else None


def conversations_of(slug: str, statuses: tuple[str, ...]) -> list[dict]:
    marks = ", ".join("?" for _ in statuses)
    with world_db.connect() as conn:
        rows = conn.execute(
            f"SELECT * FROM conversations WHERE (starter = ? OR partner = ?) "
            f"AND status IN ({marks}) ORDER BY id",
            (slug, slug, *statuses),
        ).fetchall()
    return as_dicts(rows)


def update_conversation(conversation_id: int, **values: object) -> None:
    sets = ", ".join(f"{name} = :{name}" for name in values)
    with world_db.write() as conn:
        conn.execute(f"UPDATE conversations SET {sets} WHERE id = :id",
                     {**values, "id": conversation_id})  # fmt: skip
