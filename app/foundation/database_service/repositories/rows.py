"""Small helpers shared by the repositories."""

from __future__ import annotations

import json
import sqlite3
from typing import Any

__all__ = ["as_dicts", "dumps", "loads"]


def as_dicts(rows: list[sqlite3.Row]) -> list[dict[str, Any]]:
    return [dict(row) for row in rows]


def dumps(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True)


def loads(text: str | None, default: Any = None) -> Any:
    return json.loads(text) if text else default
