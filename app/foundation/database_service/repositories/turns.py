"""The agent's ``turns`` and their ``tool_calls`` (current agent).

The long texts of a turn (its prompt, its layers, the messages) are kept whole for ever, so anyone
can see exactly what happened. They are most of a save, so they are stored packed and unpacked when
read. Turns from older saves are plain text and read the same way.
"""

from __future__ import annotations

import zlib

from app.foundation.common_service.clock import now_ms
from app.foundation.database_service.functions import agent_db
from app.foundation.database_service.repositories.rows import as_dicts

__all__ = [
    "calls_of", "finish", "get", "history", "record_call", "recent", "start", "tool_counts",
]  # fmt: skip

_FINISH_FIELDS = {
    "status", "mood", "intention", "instructions", "layers", "history_json", "output_text",
    "reasoning", "prompt_tokens", "completion_tokens", "error",
}  # fmt: skip


_PACKED = ("instructions", "layers", "history_json")
_PACK_FROM = 512  # characters: shorter texts gain nothing


def _pack(text: object) -> object:
    if not isinstance(text, str) or len(text) < _PACK_FROM:
        return text
    return zlib.compress(text.encode("utf-8"))


def _unpack(value: object) -> object:
    return zlib.decompress(value).decode("utf-8") if isinstance(value, bytes) else value


def start(round_no: int, kind: str) -> int:
    with agent_db.write() as conn:
        cursor = conn.execute(
            "INSERT INTO turns (round, kind, started_ms) VALUES (?, ?, ?)",
            (round_no, kind, now_ms()),
        )
    return int(cursor.lastrowid)


def finish(turn_id: int, **fields: object) -> None:
    unknown = set(fields) - _FINISH_FIELDS
    if unknown:
        raise ValueError(f"unknown turn fields: {sorted(unknown)}")
    fields |= {name: _pack(fields[name]) for name in _PACKED if name in fields}
    fields["finished_ms"] = now_ms()
    sets = ", ".join(f"{name} = :{name}" for name in fields)
    with agent_db.write() as conn:
        conn.execute(f"UPDATE turns SET {sets} WHERE id = :id", {**fields, "id": turn_id})


def record_call(
    turn_id: int, name: str, args: str, result: str, *, refused: bool, round_no: int, place: str
) -> None:
    with agent_db.write() as conn:
        conn.execute(
            "INSERT INTO tool_calls (turn_id, name, args, result, refused, round, place, at_ms) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (turn_id, name, args, result[:2000], int(refused), round_no, place, now_ms()),
        )


def get(turn_id: int) -> dict | None:
    with agent_db.connect() as conn:
        row = conn.execute("SELECT * FROM turns WHERE id = ?", (turn_id,)).fetchone()
    return {key: _unpack(value) for key, value in dict(row).items()} if row else None


def recent(limit: int = 20) -> list[dict]:
    with agent_db.connect() as conn:
        rows = conn.execute(
            "SELECT id, round, kind, status, mood, intention, started_ms, finished_ms, error, "
            "prompt_tokens, completion_tokens FROM turns ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()
    return as_dicts(rows)


def calls_of(turn_id: int) -> list[dict]:
    with agent_db.connect() as conn:
        rows = conn.execute(
            "SELECT * FROM tool_calls WHERE turn_id = ? ORDER BY id", (turn_id,)
        ).fetchall()
    return as_dicts(rows)


def history(limit: int) -> list[str]:
    """The stored message history of the last ``limit`` finished turns, oldest first."""
    with agent_db.connect() as conn:
        rows = conn.execute(
            "SELECT history_json FROM turns WHERE status = 'done' AND history_json IS NOT NULL "
            "ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()
    return [_unpack(row["history_json"]) for row in reversed(rows)]


def tool_counts(last_turns: int) -> list[tuple[str, int, int]]:
    """(tool name, calls, refused) over the last ``last_turns`` turns, in one query."""
    with agent_db.connect() as conn:
        rows = conn.execute(
            "SELECT name, COUNT(*), COALESCE(SUM(refused), 0) FROM tool_calls WHERE turn_id IN "
            "(SELECT id FROM turns ORDER BY id DESC LIMIT ?) GROUP BY name",
            (last_turns,),
        ).fetchall()
    return [(r[0], r[1], r[2]) for r in rows]
