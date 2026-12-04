"""Facade of the agent-to-agent domain."""

from __future__ import annotations

from app.foundation.common_service.models.tools import ToolDef
from app.sim.a2a_service.functions import speech as a2a_speech

__all__ = ["A2AManager"]


class A2AManager:
    """Agent-to-agent tools and their bookkeeping; stateless."""

    def tools(self) -> tuple[ToolDef, ...]:
        return a2a_speech.TOOLS
