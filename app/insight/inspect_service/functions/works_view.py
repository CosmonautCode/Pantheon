"""The village's building contracts for the Desk's Public works (the user's ask of 2026-12-18):
what is being built, where, by whom, and what it still needs. Joint projects are listed apart:
they build nothing on the map."""

from __future__ import annotations

from typing import Any

from app.foundation.common_service import agents
from app.world.construction_service import get_construction_manager

__all__ = ["works"]

DONE_SHOWN = 3  # finished buildings still listed, newest first


def _name(kind: str) -> str:
    return "A new house" if kind == "home" else kind.replace("_", " ").title()


def _one(c: dict) -> dict[str, Any]:
    need, have = c["need"], c["have"]
    return {
        "id": c["id"], "name": _name(c["kind"]), "status": c["status"], "rebuild": c["rebuild"],
        "site": (c.get("chosen") or {}).get("name"),
        "foreman": agents.name_of(c["foreman"]) if c.get("foreman") else None,
        "wage": c["wage"], "budget": c["budget"],
        "material": [have["construction_material"], need["construction_material"]],
        "parts": [have["parts"], need["parts"]],
        "hours": [round(have["hours"], 1), need["hours"]],
    }  # fmt: skip


def works() -> list[dict[str, Any]]:
    """Contracts under way first (oldest first), then the last few finished."""
    found = get_construction_manager().contracts()
    open_ = [_one(c) for c in found if c["status"] != "done"]
    done = [_one(c) for c in found if c["status"] == "done"][-DONE_SHOWN:]
    return open_ + done[::-1]
