"""Facade of the tool domain."""

from __future__ import annotations

from collections.abc import Iterable
from typing import Any

from pydantic_ai import Tool

from app.agent.tool_service.functions import forms as tool_forms
from app.agent.tool_service.functions import gating as tool_gating
from app.agent.tool_service.functions import registry as tool_registry
from app.agent.tool_service.functions import wrap as tool_wrap
from app.foundation.common_service.models.tools import ToolDef, TurnView

__all__ = ["ToolManager"]


class ToolManager:
    """Registers world tools and picks the ones a turn may use; stateless."""

    def register(self, defs: Iterable[ToolDef]) -> None:
        tool_registry.register(defs)

    def all_defs(self) -> list[ToolDef]:
        return tool_registry.all_defs()

    def defs_for(self, view: TurnView) -> list[ToolDef]:
        return tool_gating.for_turn(view)

    def tools_for(self, view: TurnView) -> list[Tool]:
        return [tool_wrap.build(defn) for defn in tool_gating.for_model(view)]

    async def invoke(self, defn: ToolDef, ctx: Any, kwargs: dict[str, Any]) -> str:
        """One call outside the model loop (the user's villager): same budget and records."""
        return await tool_wrap.invoke(defn, ctx, kwargs)

    def describe(self, defn: ToolDef) -> dict[str, Any]:
        return tool_forms.describe(defn)

    def check_args(self, defn: ToolDef, args: dict[str, Any]) -> dict[str, Any]:
        return tool_forms.check(defn, args)
