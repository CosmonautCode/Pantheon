"""Plug the domains together: every tool, every round hook, every view provider.

The one place that knows all domains. Called once when the world opens.
"""

from __future__ import annotations

from app.agent.tool_service import get_tool_manager
from app.fleet.runtime_service.functions import migrants, nights
from app.foundation.common_service import village_time
from app.foundation.common_service.models.tools import TurnRun
from app.insight.analytics_service import get_analytics_manager
from app.mind.memory_service import get_memory_manager
from app.mind.relationship_service import get_relationship_manager
from app.mind.social_service import get_social_manager
from app.sim.a2a_service import get_a2a_manager
from app.sim.ambition_service import get_ambition_manager
from app.sim.narrator_service import get_narrator_manager
from app.sim.rumour_service import get_rumour_manager
from app.sim.scenario_service import get_scenario_manager
from app.sim.turn_service import get_turn_manager
from app.world.animal_service import get_animal_manager
from app.world.construction_service import get_construction_manager
from app.world.disaster_service import get_disaster_manager
from app.world.economy_service import get_economy_manager
from app.world.gathering_service import get_gathering_manager
from app.world.governance_service import get_governance_manager
from app.world.item_service import get_item_manager
from app.world.justice_service import get_justice_manager
from app.world.map_service import get_map_manager
from app.world.needs_service import get_needs_manager
from app.world.neighbour_service import get_neighbour_manager
from app.world.village_service import get_village_manager
from app.world.work_service import get_work_manager

__all__ = ["wire"]

_SHELVES = ("cafe", "market", "tavern", "black_market")  # shops with a shelf to stock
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
        get_governance_manager(), get_justice_manager(), get_gathering_manager(),
        get_disaster_manager(), get_construction_manager(), get_rumour_manager(),
        get_neighbour_manager(), get_animal_manager(),
    ):  # fmt: skip
        tools.register(owner.tools())
    turns, a2a = get_turn_manager(), get_a2a_manager()
    gov, village = get_governance_manager(), get_village_manager()
    # The bedtime line comes first in the to-do, before offers and routines.
    turns.add_view_provider(
        todo=lambda slug: get_needs_manager().todo(slug, village.current_round())
    )
    # Then food: the to-do is cut from the end, and these lines must not be lost.
    turns.add_view_provider(
        todo=lambda slug: get_item_manager().urgent_todo(slug, village.current_round())
    )
    turns.add_view_provider(flags=_trade_flags)
    turns.add_view_provider(flags=get_item_manager().flags)  # plan 39: firewood in season
    turns.add_view_provider(todo=get_ambition_manager().todo)  # plan 39: what they want most
    talk = get_rumour_manager()
    turns.add_view_provider(flags=talk.flags, todo=talk.todo)  # and what they know of others
    turns.add_view_provider(
        todo=lambda slug: get_gathering_manager().todo(slug, village.current_round())
    )
    turns.add_view_provider(flags=a2a.flags, todo=a2a.todo)
    turns.add_view_provider(
        flags=gov.flags, laws=gov.laws_text, closed=gov.closed_places, banned=gov.banned
    )
    turns.add_view_provider(closed=get_village_manager().closed_now, todo=gov.todo)
    turns.add_view_provider(
        todo=lambda slug: get_work_manager().routine(slug, village.current_round())
    )
    economy, work = get_economy_manager(), get_work_manager()
    turns.add_view_provider(todo=work.todo, flags=work.flags)
    turns.add_view_provider(todo=get_justice_manager().todo, flags=get_justice_manager().flags)
    disasters = get_disaster_manager()
    turns.add_view_provider(flags=disasters.flags, todo=disasters.todo, banned=disasters.banned)
    building = get_construction_manager()
    turns.add_view_provider(flags=building.flags, todo=building.todo)  # doc 35: contracts
    turns.add_view_provider(todo=lambda slug: village.calendar_todo(village.current_round()))
    turns.add_view_provider(
        todo=lambda slug: get_item_manager().pantry_todo(slug, village.current_round())
    )
    turns.add_view_provider(
        flags=lambda run: economy.flags(run, work.keeper_of("bank")),  # plan 37: who keeps it now
        todo=lambda slug: economy.todo(slug, village.current_round(), work.keeper_of("bank")),
    )
    animals = get_animal_manager()
    turns.add_view_provider(flags=animals.flags, todo=animals.todo)  # plan 39: pets
    abroad = get_neighbour_manager()
    turns.add_view_provider(flags=abroad.flags, todo=abroad.todo)  # plan 39
    get_gathering_manager().on_held("trial", get_justice_manager().verdict)  # plan 39
    get_gathering_manager().on_held("protest", gov.protested)
    turns.add_round_hook(_economy_round)
    for hook in (
        get_map_manager().on_round,  # plan 39: those who set off last hour arrive first
        abroad.on_round,  # plan 39: at 05:00, before the boat
        get_village_manager().on_round,
        migrants.on_round,  # after the boat has docked
        animals.on_round,  # milk and eggs at 06:00, strays off the boat
        get_disaster_manager().on_round,  # doc 35: fires burn after the hour's wear
        work.on_round,  # doc 34: work blocks play their shifts before turns are chosen
        get_item_manager().on_round,
        a2a.on_round,
        gov.on_round,
        building.on_round,
        get_justice_manager().on_round,
        get_gathering_manager().on_round,  # plan 39: a marriage books a wedding
        get_rumour_manager().on_round,  # after the witnesses of the hour's crimes are known
        get_ambition_manager().on_round,
        get_narrator_manager().on_round,
        get_analytics_manager().on_round,
    ):
        turns.add_round_hook(hook)
    turns.add_after_hook(get_scenario_manager().after_round)  # plan 39: the story's end
    turns.add_after_hook(nights.keep)  # plan 39: a snapshot
    _wired = True


def _trade_flags(run: TurnRun) -> set[str]:
    """What opens the trade tools that only work now and then (plan 39, feature 2)."""
    economy = get_economy_manager()
    keeps = any(economy.shop_owner(place) == run.slug for place in _SHELVES)
    found = {"shopkeeper"} if keeps else set()
    return found | ({"boat_in"} if get_village_manager().boat_docked() else set())


async def _economy_round(round_no: int) -> None:
    economy = get_economy_manager()
    if village_time.hour_of(round_no) == 18:  # payday: employers pay the day's wages

        def pay(owner: str, worker: str, amount: int) -> None:
            economy.sale(economy.payer(owner), worker, amount, "A day's wage")
            economy.garnish(worker, amount, round_no)

        get_work_manager().payday(round_no, pay, economy.day_share)
    get_economy_manager().on_round(
        round_no,
        get_work_manager().workplaces(),
        get_needs_manager().on_sick_leave(round_no),
        get_village_manager().calendar_today(round_no),
    )
