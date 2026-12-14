"""Tool forms for the user's own villager (plan 27).

Each tool gives its description and its argument schema, taken from the same signature and
docstring the model sees. The arguments the user sends are checked against that schema.

Module-level state: one pydantic-ai ``Tool`` per tool name, built on first use.
"""

from __future__ import annotations

from typing import Any

from pydantic import ValidationError
from pydantic_ai import Tool

from app.foundation.common_service.models.tools import ToolDef

__all__ = ["check", "describe", "reset"]

_tools: dict[str, Tool] = {}


def _tool(defn: ToolDef) -> Tool:
    found = _tools.get(defn.name)
    if found is None:
        found = _tools[defn.name] = Tool(defn.func, takes_ctx=True, name=defn.name)
    return found


def describe(defn: ToolDef) -> dict[str, Any]:
    tool = _tool(defn)
    return {
        "name": defn.name,
        "about": tool.description or "",
        "schema": tool.function_schema.json_schema,
        "tier": defn.tier,
        "minutes": defn.minutes,
    }


def check(defn: ToolDef, args: dict[str, Any]) -> dict[str, Any]:
    """The arguments as the tool takes them. Raises ``ValueError`` when they do not fit."""
    try:
        return dict(_tool(defn).function_schema.validator.validate_python(args))
    except ValidationError as err:
        problems = "; ".join(
            f"{'.'.join(str(p) for p in e['loc']) or 'arguments'}: {e['msg']}" for e in err.errors()
        )
        raise ValueError(problems) from err


def reset() -> None:
    _tools.clear()
