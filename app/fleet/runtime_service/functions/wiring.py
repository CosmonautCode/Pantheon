"""Plug the domains together: every tool, every round hook, every view provider.

The one place that knows all domains. Called once when the world opens.
"""

from __future__ import annotations

from app.agent.tool_service import get_tool_manager
from app.mind.memory_service import get_memory_manager
from app.mind.relationship_service import get_relationship_manager
from app.mind.social_service import get_social_manager
from app.sim.a2a_service import get_a2a_manager
from app.sim.turn_service import get_turn_manager
from app.world.map_service import get_map_manager
from app.world.needs_service import get_needs_manager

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
    ):  # fmt: skip
        tools.register(owner.tools())
    _wired = True
