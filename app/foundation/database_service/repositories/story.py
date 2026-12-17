"""Queries for the story of a run (doc 34 section 3): the figures on the ending popup."""

from __future__ import annotations

from collections import Counter

from app.foundation.database_service.functions import world_db
from app.foundation.database_service.repositories.rows import loads

__all__ = ["actors", "count_kinds", "daily_snapshots", "flow_totals", "laws_in_force", "span",
           "talk_pair", "top_accused"]  # fmt: skip


def _marks(kinds: tuple[str, ...]) -> str:
    return ",".join("?" for _ in kinds)


def count_kinds(kinds: tuple[str, ...]) -> Counter[str]:
    with world_db.connect() as conn:
        rows = conn.execute(f"SELECT kind, COUNT(*) AS n FROM events WHERE kind IN "
                            f"({_marks(kinds)}) GROUP BY kind", kinds).fetchall()  # fmt: skip
    return Counter({r["kind"]: r["n"] for r in rows})


def actors(kinds: tuple[str, ...]) -> list[tuple[str, int]]:
    """Who did these things, most first."""
    with world_db.connect() as conn:
        rows = conn.execute(f"SELECT actor, COUNT(*) AS n FROM events WHERE kind IN "
                            f"({_marks(kinds)}) AND actor IS NOT NULL GROUP BY actor "
                            "ORDER BY n DESC", kinds).fetchall()  # fmt: skip
    return [(r["actor"], r["n"]) for r in rows]


def talk_pair(kinds: tuple[str, ...]) -> tuple[str, str, int] | None:
    """The two villagers who spoke to each other most (either way round)."""
    with world_db.connect() as conn:
        rows = conn.execute(f"SELECT actor, target, COUNT(*) AS n FROM events WHERE kind IN "
                            f"({_marks(kinds)}) AND target IS NOT NULL GROUP BY actor, target",
                            kinds).fetchall()  # fmt: skip
    pairs: Counter[tuple[str, str]] = Counter()
    for r in rows:
        pairs[tuple(sorted((r["actor"], r["target"])))] += r["n"]
    if not pairs:
        return None
    (a, b), n = pairs.most_common(1)[0]
    return a, b, n


def span() -> tuple[int, int]:
    """Milliseconds of real time from the first event to the last."""
    with world_db.connect() as conn:
        row = conn.execute("SELECT MIN(at_ms) AS a, MAX(at_ms) AS b FROM events").fetchone()
    return int(row["a"] or 0), int(row["b"] or 0)


def daily_snapshots() -> list[dict]:
    """One snapshot a day (the first hour of each day), and the last one."""
    with world_db.connect() as conn:
        rows = conn.execute(
            "SELECT round, data FROM metric_snapshots WHERE round % 24 = 0 "
            "OR round = (SELECT MAX(round) FROM metric_snapshots) ORDER BY round"
        ).fetchall()
    return [{"round": r["round"], **loads(r["data"], {})} for r in rows]


def top_accused() -> tuple[str, int] | None:
    with world_db.connect() as conn:
        row = conn.execute("SELECT accused, COUNT(*) AS n FROM complaints GROUP BY accused "
                           "ORDER BY n DESC LIMIT 1").fetchone()  # fmt: skip
    return (row["accused"], row["n"]) if row else None


def laws_in_force() -> int:
    with world_db.connect() as conn:
        return int(conn.execute("SELECT COUNT(*) FROM laws WHERE active = 1").fetchone()[0])


def flow_totals() -> dict[str, int]:
    """Food made and eaten, and money in and out of the island, over the whole run."""
    with world_db.connect() as conn:
        row = conn.execute("SELECT SUM(food_produced) AS made, SUM(food_consumed) AS eaten, "
                           "SUM(money_earned) AS earned, SUM(money_spent) AS spent "
                           "FROM metric_flows").fetchone()  # fmt: skip
    return {k: int(row[k] or 0) for k in ("made", "eaten", "earned", "spent")}
