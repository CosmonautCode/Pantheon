"""Every world tool, registered once at start-up by the composition root.

Module-level state: tools by name. A name may be registered once.
"""

from __future__ import annotations

from collections.abc import Iterable

from app.foundation.common_service.models.tools import ToolDef

__all__ = ["all_defs", "get", "register", "reset"]

_tools: dict[str, ToolDef] = {}


def register(defs: Iterable[ToolDef]) -> None:
    for defn in defs:
        if defn.name in _tools and _tools[defn.name] is not defn:
            raise ValueError(f"tool registered twice: {defn.name}")
        _tools[defn.name] = defn


def get(name: str) -> ToolDef | None:
    return _tools.get(name)


def all_defs() -> list[ToolDef]:
    return list(_tools.values())


def reset() -> None:
    _tools.clear()
