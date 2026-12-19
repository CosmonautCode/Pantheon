"""Facade of the gathering domain: village events, and the occasions the game books itself."""

from __future__ import annotations

from app.foundation.common_service.models.tools import ToolDef
from app.world.gathering_service.functions import hold as gathering_hold
from app.world.gathering_service.functions import occasions as gathering_occasions
from app.world.gathering_service.functions import scenes as gathering_scenes
from app.world.gathering_service.functions import tools as gathering_tools

__all__ = ["GatheringManager"]


class GatheringManager:
    """Events, occasions and their scenes; stateless."""

    def starting(self, round_no: int, busy: set[str]) -> list[dict]:
        """This hour's scenes. Those expected have walked there, except the ``busy``."""
        return gathering_scenes.starting(round_no, busy)

    async def hold(self, event: dict, round_no: int) -> None:
        await gathering_hold.hold(event, round_no)

    def on_held(self, scene: str, outcome: gathering_hold.Outcome) -> None:
        """What another domain makes of a scene when it ends (a trial's verdict)."""
        gathering_hold.on_held(scene, outcome)

    def book(self, scene: str, round_no: int, **who: object) -> int | None:
        """Plan an occasion (``kinds.KINDS``). ``None`` when it cannot be held."""
        return gathering_occasions.book(scene, round_no, **who)

    def todo(self, slug: str, round_no: int) -> list[str]:
        return gathering_occasions.todo(slug, round_no)

    async def on_round(self, round_no: int) -> None:
        """Book what the last hour calls for: a wedding after a marriage, and so on."""
        gathering_occasions.find_causes(round_no)

    def tools(self) -> tuple[ToolDef, ...]:
        return gathering_tools.TOOLS
