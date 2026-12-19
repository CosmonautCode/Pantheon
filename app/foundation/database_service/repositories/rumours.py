"""``rumours`` and ``rumour_hops``: the stories people tell about each other, and who heard each
one from whom, in which words."""

from __future__ import annotations

from app.foundation.database_service.functions import world_db
from app.foundation.database_service.repositories.rows import as_dicts

__all__ = [
    "add", "add_hop", "exists", "get", "hops", "known_by", "latest", "learnt", "prune", "touch",
    "uncover",
]  # fmt: skip


def add(
    about: str, text: str, source: str, round_no: int, *, trait: str = "", sign: int = 0,
    weight: int = 0, event_id: int | None = None, secret: bool = False,
) -> int | None:  # fmt: skip
    """A new story. ``source`` names what it came from, once: ``None`` when it is known already."""
    with world_db.write() as conn:
        cursor = conn.execute(
            "INSERT OR IGNORE INTO rumours (about, trait, sign, weight, text, event_id, source, "
            "secret, since_round, last_round) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (about, trait, sign, weight, text, event_id, source, int(secret), round_no, round_no),
        )
    return int(cursor.lastrowid) if cursor.rowcount else None


def add_hop(
    rumour_id: int, to_slug: str, round_no: int, *, from_slug: str | None = None, words: str = "",
    belief: float = 1.0,
) -> None:  # fmt: skip
    with world_db.write() as conn:
        conn.execute(
            "INSERT INTO rumour_hops (rumour_id, from_slug, to_slug, round, words, belief) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (rumour_id, from_slug, to_slug, round_no, words[:300], belief),
        )


def _rows(sql: str, *args: object) -> list[dict]:
    with world_db.connect() as conn:
        return as_dicts(conn.execute(sql, args).fetchall())


def exists(source: str) -> bool:
    return bool(_rows("SELECT 1 FROM rumours WHERE source = ?", source))


def get(rumour_id: int) -> dict | None:
    return next(iter(_rows("SELECT * FROM rumours WHERE id = ?", rumour_id)), None)


def latest(limit: int = 60) -> list[dict]:
    """The stories that were told or seen most recently."""
    return _rows("SELECT * FROM rumours ORDER BY last_round DESC, id DESC LIMIT ?", limit)


def hops(rumour_id: int) -> list[dict]:
    return _rows("SELECT * FROM rumour_hops WHERE rumour_id = ? ORDER BY id", rumour_id)


def known_by(slug: str, *, since: int = 0) -> list[dict]:
    """The stories ``slug`` knows that were alive at or after hour ``since``, newest first, each
    with how much they believe it and who told them first (``None``: they saw it)."""
    return _rows(
        "SELECT r.*, MAX(h.belief) AS belief, "
        "(SELECT f.from_slug FROM rumour_hops f WHERE f.rumour_id = r.id AND f.to_slug = h.to_slug "
        " ORDER BY f.id LIMIT 1) AS told_by "
        "FROM rumour_hops h JOIN rumours r ON r.id = h.rumour_id "
        "WHERE h.to_slug = ? AND r.last_round >= ? GROUP BY r.id ORDER BY r.last_round DESC, r.id "
        "DESC",
        slug, since,
    )  # fmt: skip


def learnt(rumour_id: int) -> set[str]:
    return {r["to_slug"] for r in _rows(
        "SELECT DISTINCT to_slug FROM rumour_hops WHERE rumour_id = ?", rumour_id)}  # fmt: skip


def touch(rumour_id: int, round_no: int) -> None:
    """It was told again, so it lives on."""
    with world_db.write() as conn:
        conn.execute("UPDATE rumours SET last_round = ? WHERE id = ?", (round_no, rumour_id))


def uncover(rumour_id: int) -> None:
    """A secret too many people know is no secret."""
    with world_db.write() as conn:
        conn.execute("UPDATE rumours SET secret = 0 WHERE id = ?", (rumour_id,))


def prune(before: int) -> None:
    """Forget the stories nobody has told since hour ``before``."""
    with world_db.write() as conn:
        conn.execute("DELETE FROM rumour_hops WHERE rumour_id IN "
                     "(SELECT id FROM rumours WHERE last_round < ?)", (before,))  # fmt: skip
        conn.execute("DELETE FROM rumours WHERE last_round < ?", (before,))
