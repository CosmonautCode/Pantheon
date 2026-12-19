"""Facade of the narrator domain: the Overseer and the system characters."""

from __future__ import annotations

from app.foundation.common_service.models.tools import ToolDef
from app.sim.narrator_service.functions import avatar as narrator_avatar
from app.sim.narrator_service.functions import director as narrator_director
from app.sim.narrator_service.functions import god as narrator_god
from app.sim.narrator_service.functions import god_world as narrator_god_world
from app.sim.narrator_service.functions import news as narrator_news
from app.sim.narrator_service.functions import night as narrator_night
from app.sim.narrator_service.functions import overseer as narrator_overseer
from app.sim.narrator_service.functions import press as narrator_press
from app.sim.narrator_service.functions import printer as narrator_printer
from app.sim.narrator_service.functions import revival as narrator_revival
from app.sim.narrator_service.functions import scripts as narrator_scripts
from app.sim.narrator_service.functions import statue as narrator_statue
from app.sim.narrator_service.functions import summary as narrator_summary
from app.sim.narrator_service.functions import world_events as narrator_world_events
from app.sim.turn_service import get_turn_manager

__all__ = ["NarratorManager"]


class NarratorManager:
    """Speaks for the world; stateless."""

    def overseer_message(self, slug: str | None, text: str) -> int:
        return narrator_overseer.message(slug, text)

    def appear(self, place: str, text: str | None) -> int:
        return narrator_avatar.appear(place, text)

    def avatar(self, action: str, **params: object) -> int:
        """move, leave, say, give or act. Raises ``ValueError`` on bad input."""
        handlers = {"move": narrator_avatar.move, "leave": narrator_avatar.leave,
                    "say": narrator_avatar.say, "give": narrator_avatar.give,
                    "act": narrator_avatar.act}  # fmt: skip
        if action not in handlers:
            raise ValueError(f"action must be one of {', '.join(handlers)}")
        return handlers[action](**params)

    def dead(self) -> list[dict]:
        return narrator_revival.dead()

    def revive(self, slug: str) -> dict:
        """Doc 34: the Overseer revives a dead villager. Raises ``ValueError``."""
        return narrator_revival.revive(slug)

    def overseer_at(self) -> str | None:
        return narrator_avatar.where()

    def god(self, action: str, **params: object) -> int:
        """One god tool (see ``functions/god.py``). Raises ``ValueError`` on bad input."""
        return narrator_god.act(action, **params)

    def custom_items(self) -> list[dict]:
        return narrator_god_world.list_items()

    def create_script(self, round_no: int, **spec: object) -> int:
        return narrator_scripts.create(round_no, **spec)

    def cancel_script(self, script_id: int) -> None:
        narrator_scripts.cancel(script_id)

    def script_actions(self) -> tuple[str, ...]:
        return narrator_scripts.actions()

    def script_metrics(self) -> dict:
        return {"metrics": narrator_scripts.METRICS, "ops": tuple(narrator_scripts.OPS)}

    def news_kinds(self) -> frozenset[str]:
        """The kinds of event worth a line in the paper."""
        return narrator_news.BIG

    def mood_of_the_story(self, round_no: int) -> dict:
        """How tense the village is, for how long it has been quiet, and what was played."""
        return narrator_director.view(round_no)

    def world_event_kinds(self) -> tuple[str, ...]:
        return narrator_world_events.KINDS

    def inbox(self) -> list[dict]:
        """Prayers at the Statue of Themis, and lines said to the figure, newest first."""
        return narrator_overseer.inbox()

    def world_event(self, kind: str, text: str) -> int:
        return narrator_overseer.world_event(kind, text)

    def tools(self) -> tuple[ToolDef, ...]:
        return narrator_statue.TOOLS + narrator_press.TOOLS

    async def on_round(self, round_no: int) -> None:
        """The Story Director, the Printer at 07:00, the night work at 02:00."""
        narrator_scripts.run_due(round_no)
        if get_turn_manager().deserted():
            return  # nobody to write for or to write about: no paper, summary or diaries
        narrator_director.on_round(round_no)
        await narrator_summary.summarise_due(round_no)
        await narrator_printer.print_due(round_no)
        await narrator_night.night_due(round_no)
