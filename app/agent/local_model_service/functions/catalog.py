"""The recommended models (``data/catalog.json``). The engine runs any GGUF file: this list
only recommends (plan 28, D2)."""

from __future__ import annotations

import json
from functools import cache
from pathlib import Path
from typing import Any

__all__ = ["CATALOG_PATH", "entries", "entry"]

CATALOG_PATH = Path(__file__).resolve().parent.parent / "data" / "catalog.json"


@cache
def _load() -> tuple[dict[str, Any], ...]:
    data = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    return tuple(sorted(data["models"], key=lambda m: m["rank"]))


def entries() -> list[dict[str, Any]]:
    return [dict(m) for m in _load()]


def entry(model_id: str) -> dict[str, Any] | None:
    return next((dict(m) for m in _load() if m["id"] == model_id), None)
