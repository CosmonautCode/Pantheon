"""Facade of the disaster domain: fires and insurance, the Radio Station, aid from the Mainland
(responders and soldiers), evacuation and the outbreak (doc 35)."""

from __future__ import annotations

from app.foundation.common_service.models.tools import ToolDef, TurnRun
from app.world.disaster_service.functions import aid as disaster_aid
from app.world.disaster_service.functions import command as disaster_command
from app.world.disaster_service.functions import evacuation as disaster_evacuation
from app.world.disaster_service.functions import fire as disaster_fire
from app.world.disaster_service.functions import fire_roll as disaster_fire_roll
from app.world.disaster_service.functions import fire_tools as disaster_fire_tools
from app.world.disaster_service.functions import flights as disaster_flights
from app.world.disaster_service.functions import insurance as disaster_insurance
from app.world.disaster_service.functions import notice as disaster_notice
from app.world.disaster_service.functions import outbreak as disaster_outbreak
from app.world.disaster_service.functions import outbreak_tools as disaster_outbreak_tools
from app.world.disaster_service.functions import panic as disaster_panic
from app.world.disaster_service.functions import radio as disaster_radio
from app.world.disaster_service.functions import troops as disaster_troops
from app.world.disaster_service.functions import visitors as disaster_visitors
from app.world.map_service import get_map_manager
from app.world.village_service import get_village_manager

__all__ = ["DisasterManager"]


class DisasterManager:
    """Disasters and what follows them; stateless."""

    async def on_round(self, round_no: int) -> None:
        seed = get_village_manager().seed()
        weather = get_map_manager().weather(seed, round_no)
        disaster_fire_roll.roll(round_no, weather, seed)
        disaster_fire.on_round(round_no, weather, seed)
        disaster_notice.on_round(round_no)
        disaster_insurance.on_round(round_no)
        disaster_radio.deliver(round_no)
        disaster_aid.on_round(round_no, weather)
        disaster_outbreak.on_round(round_no)
        disaster_troops.on_round(round_no)  # the soldiers see where the zombies went
        disaster_evacuation.on_round(round_no)
        get_map_manager().tidy_boards()

    def flags(self, run: TurnRun) -> set[str]:
        return (disaster_notice.flags(run) | disaster_visitors.flags(run)
                | disaster_troops.flags(run) | disaster_outbreak_tools.flags(run)
                | disaster_evacuation.flags(run) | disaster_command.flags(run))  # fmt: skip

    def todo(self, slug: str) -> list[str]:
        return (disaster_notice.todo(slug) + disaster_outbreak_tools.todo(slug)
                + disaster_evacuation.todo(slug) + disaster_command.todo(slug))  # fmt: skip

    def seen(self, place: str, viewer: str) -> list[str]:
        """What a villager at ``place`` sees of the disasters: responders, zombies."""
        found = disaster_outbreak_tools.seen(place, viewer)
        here = disaster_visitors.at(place)
        return found + ([here] if here else [])

    # --- Fire ---------------------------------------------------------------------------

    def fires(self) -> dict[str, int]:
        return disaster_fire.burning()

    def start_fire(self, place: str, level: int, round_no: int, cause: str = "overseer") -> int:
        return disaster_fire.start(place, level, round_no, cause)

    def put_out(self, place: str, round_no: int) -> None:
        disaster_fire.stop(place, round_no, "put out by the Overseer")

    def clear_burnt(self, place: str) -> None:
        disaster_fire.clear_burnt(place)

    def can_burn(self, place: str) -> bool:
        return disaster_fire.can_burn(place)

    # --- Aid, the outbreak, evacuation (the Overseer) -------------------------------------

    def send_aid(self, kind: str, round_no: int) -> dict[str, str]:
        """The Overseer's aid. Returns who must be told at once, and what: the governor."""
        disaster_aid.send(kind, round_no, free=True)
        return disaster_command.alert(kind, round_no)

    def recall_aid(self, round_no: int) -> int:
        """Every crew walks back to its helicopter. Returns how many helicopters will leave."""
        return disaster_flights.dismiss(None, round_no)

    def mission_tick(self, round_no: int, playing: bool = True) -> bool:
        """A step of the helicopters' missions (real time). True when the map changed."""
        return disaster_flights.tick(round_no, playing)

    def visitors(self) -> list[dict]:
        return disaster_visitors.all_()

    def start_outbreak(self, patient: str, round_no: int) -> None:
        disaster_outbreak.start(patient, round_no)

    def cure_outbreak(self, round_no: int) -> int:
        return disaster_outbreak.cure_all(round_no)

    def forget(self, slug: str) -> None:
        """``slug`` is no longer infected or a zombie (the Overseer struck them down)."""
        disaster_outbreak.forget(slug)

    def zombies(self) -> dict[str, int]:
        return disaster_outbreak.zombies()

    def alarm(self, round_no: int) -> dict[str, str]:
        """Who shares a place with a zombie now, and what each of them sees."""
        return disaster_panic.alarm(round_no)

    def danger(self, slug: str) -> str | None:
        return disaster_panic.danger(slug)

    def banned(self, slug: str) -> set[str]:
        return disaster_panic.banned(slug)

    def zombies_attack(self, round_no: int) -> list[str]:
        return disaster_outbreak.attack(round_no)

    def zombie_hit(self, zombie: str, attacker: str, round_no: int) -> bool:
        """A punch or shove at a zombie. True when the attacker was bitten."""
        return disaster_outbreak.on_punch(attacker, zombie, round_no)

    def evacuate(self, round_no: int, by: str | None, forced: bool) -> None:
        disaster_evacuation.start(round_no, by, forced, crime=False)

    def evacuation(self) -> dict | None:
        return disaster_evacuation.state()

    def tools(self) -> tuple[ToolDef, ...]:
        return (disaster_fire_tools.TOOLS + disaster_insurance.TOOLS + disaster_radio.TOOLS
                + disaster_aid.TOOLS + disaster_command.TOOLS
                + disaster_visitors.TOOLS + disaster_troops.TOOLS
                + disaster_outbreak_tools.TOOLS + disaster_panic.TOOLS
                + disaster_evacuation.TOOLS)  # fmt: skip
