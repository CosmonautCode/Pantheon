"""Village events (doc 05 section 5). Joint projects are gone (the user's rule of 2026-12-18): they
built nothing on the map, so the village builds only by contract (construction_service)."""

from __future__ import annotations

from pydantic_ai import RunContext

from app.foundation.common_service import agents, village_time
from app.foundation.common_service.models.tools import Refused, ToolDef, TurnRun
from app.foundation.database_service.repositories import events, public
from app.world.map_service import get_map_manager

__all__ = ["TOOLS", "list_events", "propose_event", "rsvp_event"]

_SQUARE = frozenset({"square"})
_PUBLIC = frozenset({"square", "town_hall", "cafe"})


def _me(run: TurnRun) -> str:
    return agents.name_of(run.slug).split()[0]


async def propose_event(ctx: RunContext[TurnRun], title: str, place: str, in_hours: int) -> str:
    """Announce a village event (a party, a debate, a market day, a memorial).

    Args:
        title: What it is.
        place: Where it happens.
        in_hours: How many village hours from now it starts (1 to 48).
    """
    run = ctx.deps
    key = get_map_manager().resolve(place)
    if key is None:
        raise Refused(f"There is no place called {place}.")
    when = run.round + max(1, min(48, in_hours))
    eid = public.add_event(run.slug, title.strip()[:120], key, when)
    where = get_map_manager().place(key).name
    events.record(
        run, "event_proposed", f'{_me(run)} invites everyone to "{title.strip()}" at {where}, '
        f"{village_time.label(when)}.", data={"reach": "village", "event": eid},
    )  # fmt: skip
    return f"Event #{eid} is announced. You are going."


async def rsvp_event(ctx: RunContext[TurnRun], event_id: int) -> str:
    """Say you will come to a village event.

    Args:
        event_id: The event's number.
    """
    run = ctx.deps
    if not any(e["id"] == event_id for e in public.events_planned()):
        raise Refused(f"There is no planned event #{event_id}.")
    public.rsvp(event_id, run.slug)
    return "You will be there. Be at the place on time."


async def list_events(ctx: RunContext[TurnRun]) -> str:
    """The village events coming up."""
    found = public.events_planned()
    maps = get_map_manager()
    return (
        "\n".join(
            f"#{e['id']} {e['title']} at {maps.place(e['place']).name}, "
            f"{village_time.label(e['round'])} ({len(public.rsvps(e['id']))} going)"
            for e in found
        )
        or "Nothing is planned."
    )


TOOLS = (
    ToolDef(propose_event, tier="place", places=_SQUARE, minutes=5),
    ToolDef(rsvp_event, tier="place", places=_PUBLIC, minutes=1),
    ToolDef(list_events, tier="place", places=_PUBLIC, minutes=1),
)
