"""Village events and joint projects (doc 05 sections 5 and 6)."""

from __future__ import annotations

from pydantic_ai import RunContext

from app.foundation.common_service import agents, village_time
from app.foundation.common_service.models.tools import Refused, ToolDef, TurnRun
from app.foundation.database_service.repositories import bodies, events, items, public
from app.world.map_service import get_map_manager

__all__ = [
    "TOOLS", "check_projects", "contribute", "list_events", "propose_event", "rsvp_event",
    "start_project",
]  # fmt: skip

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


async def start_project(ctx: RunContext[TurnRun], name: str, goal: str, parts_needed: int) -> str:
    """Start a joint project (a well, a stage, a bridge) that others can build with parts.

    Args:
        name: Its name.
        goal: What it will do for the village.
        parts_needed: How many parts it takes (5 to 40).
    """
    run = ctx.deps
    need = max(5, min(40, parts_needed))
    pid = public.add_project(run.slug, name.strip()[:80], goal.strip()[:200], need, run.round)
    events.record(
        run, "project_started", f'{_me(run)} started a project: "{name.strip()}" ({need} parts '
        f"needed). {goal.strip()}", data={"reach": "village", "project": pid},
    )  # fmt: skip
    return f"Project #{pid} is started."


async def contribute(ctx: RunContext[TurnRun], project_id: int, parts: int) -> str:
    """Give parts you carry to a joint project.

    Args:
        project_id: The project's number.
        parts: How many parts you give.
    """
    run = ctx.deps
    project = public.get_project(project_id)
    if not project or project["status"] != "open":
        raise Refused(f"There is no open project #{project_id}.")
    given = 0
    for _ in range(max(1, parts)):
        item_id = items.take_one(run.slug, "parts")
        if item_id is None:
            break
        items.move(item_id, None, "gone")
        given += 1
    if not given:
        raise Refused("You carry no parts. Work at the Workshop or buy some at the Market.")
    have = public.contribute(project_id, run.slug, given, 0)
    events.record(run, "contributed", f"{_me(run)} gave {given} parts to {project['name']}.",
                  data={"project": project_id, "public_record": True})  # fmt: skip
    if have >= project["parts_needed"]:
        public.set_project_status(project_id, "done")
        for body in bodies.all_bodies():
            if body.status != "faded":
                bodies.add_stats(body.slug, mood=5)
        events.record(run, "project_done", f'The village finished "{project["name"]}"!',
                      data={"reach": "village", "project": project_id})  # fmt: skip
        return f"That was the last of it: {project['name']} is finished!"
    return f"{project['name']} now has {have} of {project['parts_needed']} parts."


async def check_projects(ctx: RunContext[TurnRun]) -> str:
    """The joint projects and how far along they are."""
    found = public.projects(None)
    return (
        "\n".join(
            f"#{p['id']} {p['name']} [{p['status']}]: {p['parts_have']}/{p['parts_needed']} parts. "
            f"{p['goal']}"
            for p in found[-8:]
        )
        or "No projects yet."
    )


TOOLS = (
    ToolDef(propose_event, tier="place", places=_SQUARE, minutes=5),
    ToolDef(rsvp_event, tier="place", places=_PUBLIC, minutes=1),
    ToolDef(list_events, tier="place", places=_PUBLIC, minutes=1),
    ToolDef(start_project, tier="place", places=_SQUARE, minutes=10),
    ToolDef(contribute, tier="place", places=frozenset({"square", "workshop"}), minutes=5),
    ToolDef(check_projects, tier="place", places=_PUBLIC, minutes=1),
)
