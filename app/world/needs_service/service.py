"""Facade of the needs domain: decay, fainting, death, and the body in words."""

from __future__ import annotations

from app.foundation.common_service.models.tools import ToolDef
from app.foundation.database_service.models import Body
from app.world.needs_service.functions import bedtime as needs_bedtime
from app.world.needs_service.functions import collapse as needs_collapse
from app.world.needs_service.functions import decay as needs_decay
from app.world.needs_service.functions import describe as needs_describe
from app.world.needs_service.functions import needs_rules
from app.world.needs_service.functions import sick_leave as needs_sick_leave
from app.world.needs_service.functions import tools as needs_tools

__all__ = ["NeedsManager"]


class NeedsManager:
    """Keeps bodies ticking; stateless."""

    def tick_all(self, round_no: int) -> list[Body]:
        return needs_decay.tick_all(round_no)

    def die(self, body: Body, round_no: int, why: str) -> None:
        needs_collapse.die(body, round_no, why)

    def die_if_spent(self, slug: str, round_no: int, why: str) -> bool:
        return needs_collapse.die_if_spent(slug, round_no, why)

    def describe(self, body: Body) -> str:
        return needs_describe.describe(body)

    def urgent(self, body: Body) -> bool:
        return needs_describe.urgent(body)

    def todo(self, slug: str, round_no: int) -> list[str]:
        return needs_bedtime.todo(slug, round_no) + needs_sick_leave.todo(slug, round_no)

    def start_sick_leave(self, slug: str, round_no: int) -> None:
        needs_sick_leave.start(slug, round_no)

    def on_sick_leave(self, round_no: int) -> set[str]:
        return needs_sick_leave.on_leave(round_no)

    def too_tired_to_talk(self, body: Body, round_no: int) -> bool:
        return needs_bedtime.too_tired_to_talk(body, round_no)

    def is_bedtime(self, round_no: int) -> bool:
        return needs_rules.is_bedtime(round_no)

    def sleep_rules(self) -> dict:
        return needs_rules.get()

    def set_sleep_rules(self, **rules) -> dict:
        return needs_rules.set_rules(**rules)

    def tools(self) -> tuple[ToolDef, ...]:
        return needs_tools.TOOLS
