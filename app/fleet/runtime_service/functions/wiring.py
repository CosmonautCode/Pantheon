"""Plug the domains together: every tool, every round hook, every view provider.

The one place that knows all domains. Called once when the world opens.
"""

from __future__ import annotations

from app.agent.tool_service import get_tool_manager
from app.mind.memory_service import get_memory_manager
from app.mind.relationship_service import get_relationship_manager
from app.mind.social_service import get_social_manager
from app.sim.a2a_service import get_a2a_manager
from app.sim.narrator_service import get_narrator_manager
from app.sim.turn_service import get_turn_manager
from app.world.economy_service import get_economy_manager
from app.world.item_service import get_item_manager
from app.world.map_service import get_map_manager
from app.world.needs_service import get_needs_manager
from app.world.work_service import get_work_manager

__all__ = ["wire"]

_wired = False


def wire() -> None:
    global _wired
    if _wired:
        return
    tools = get_tool_manager()
    for owner in (
        get_map_manager(), get_needs_manager(), get_memory_manager(),
        get_relationship_manager(), get_social_manager(), get_a2a_manager(), get_turn_manager(),
        get_economy_manager(), get_item_manager(), get_work_manager(), get_narrator_manager(),
    ):  # fmt: skip
        tools.register(owner.tools())
    turns, a2a = get_turn_manager(), get_a2a_manager()
    turns.add_view_provider(flags=a2a.flags, todo=a2a.todo)
    turns.add_round_hook(a2a.on_round)
    _wired = True
