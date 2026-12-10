"""The library's files (plan 18): one JSON file per map or agent, in ``library/maps`` and
``library/agents``. A file that cannot be read or parsed is skipped, not fatal."""

from __future__ import annotations

import json
import logging
import re
from pathlib import Path
from typing import Any

__all__ = ["read_all", "remove", "slug", "unique", "write"]

log = logging.getLogger(__name__)


def read_all(folder: Path) -> list[dict[str, Any]]:
    found = []
    for path in sorted(folder.glob("*.json")) if folder.is_dir() else []:
        try:
            found.append(json.loads(path.read_text(encoding="utf-8")))
        except (OSError, json.JSONDecodeError) as err:
            log.warning("skipping %s: %s", path, err)
    return found


def write(folder: Path, name: str, data: dict[str, Any]) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"{name}.json").write_text(json.dumps(data, indent=1), encoding="utf-8")


def remove(folder: Path, name: str) -> bool:
    path = folder / f"{name}.json"
    if not path.is_file():
        return False
    path.unlink()
    return True


def slug(text: str, joiner: str = "-") -> str:
    """Lower-case letters and digits joined by ``joiner``, e.g. "My Map!" -> "my-map"."""
    found = re.sub(r"[^a-z0-9]+", joiner, text.lower()).strip(joiner)
    return found[:30].rstrip(joiner) or "untitled"


def unique(base: str, taken: set[str], joiner: str = "-") -> str:
    if base not in taken:
        return base
    n = 2
    while f"{base}{joiner}{n}" in taken:
        n += 1
    return f"{base}{joiner}{n}"
