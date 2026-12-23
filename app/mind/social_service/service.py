"""Facade of the social domain: the nine layers, diary, soul, to-do, self-care."""

from __future__ import annotations

from collections.abc import Callable

from app.foundation.common_service.models.prompt_layers import ComposedPrompt, PromptLayers
from app.foundation.common_service.models.tools import ToolDef
from app.mind.social_service.functions import background as social_background
from app.mind.social_service.functions import layers as social_layers
from app.mind.social_service.functions import tools as social_tools

__all__ = ["SocialManager"]


class SocialManager:
    """Builds the prompt layers and runs the diary and self-care; stateless."""

    async def build_layers(self, **parts: object) -> PromptLayers:
        return await social_layers.build(**parts)  # type: ignore[arg-type]

    def compose(self, layers: PromptLayers) -> ComposedPrompt:
        return social_layers.compose(layers)

    def split(self, composed: ComposedPrompt) -> tuple[str, str]:
        """``(shared, own)``: the system prompt and the turn's own context."""
        return social_layers.split(composed)

    async def nightly_diary(
        self, round_no: int, *, extra: str = "", read: Callable[[str], str] | None = None
    ) -> int | None:
        return await social_background.nightly_diary(round_no, extra=extra, read=read)

    async def self_care(self, round_no: int) -> int:
        return await social_background.self_care(round_no)

    def tools(self) -> tuple[ToolDef, ...]:
        return social_tools.TOOLS
