"""Groups (doc 05 section 5): shared purpose, a private group chat that reaches members
wherever they are.
"""

from __future__ import annotations

from pydantic_ai import RunContext

from app.foundation.common_service import agents
from app.foundation.common_service.models.tools import Refused, ToolDef, TurnRun
from app.foundation.database_service.repositories import events, groups
from app.sim.a2a_service.functions import common

__all__ = [
    "TOOLS", "form_group", "group_say", "invite_to_group", "join_group", "leave_group",
    "my_groups",
]  # fmt: skip


def _me(run: TurnRun) -> str:
    return agents.name_of(run.slug).split()[0]


def _mine(run: TurnRun, group_id: int) -> dict:
    found = groups.get(group_id)
    if not found or run.slug not in groups.members(group_id):
        raise Refused(f"You are not in group #{group_id}.")
    return found


async def form_group(ctx: RunContext[TurnRun], name: str, purpose: str) -> str:
    """Found a group: a club, a guild or a party with a shared purpose.

    Args:
        name: Its name.
        purpose: What it is for.
    """
    run = ctx.deps
    gid = groups.add(run.slug, name.strip()[:60], purpose.strip()[:200], run.round)
    events.record(run, "group_formed", f'{_me(run)} founded "{name.strip()}": {purpose.strip()}',
                  data={"group": gid})  # fmt: skip
    return f"Group #{gid} is founded. Invite people with invite_to_group."


async def invite_to_group(ctx: RunContext[TurnRun], group_id: int, villager: str) -> str:
    """Invite a villager here to your group.

    Args:
        group_id: The group's number.
        villager: Who you invite.
    """
    run = ctx.deps
    found = _mine(run, group_id)
    body = common.here(run, villager)
    if body.slug in groups.members(group_id):
        raise Refused(f"{body.first_name} is already a member.")
    groups.set_member(group_id, body.slug, "invited")
    text = f'{_me(run)} invited {body.first_name} to join "{found["name"]}".'
    events.record(run, "invited", text, target=body.slug, data={"group": group_id})
    return f"You invited {body.first_name}."


async def join_group(ctx: RunContext[TurnRun], group_id: int) -> str:
    """Join a group you were invited to.

    Args:
        group_id: The group's number.
    """
    run = ctx.deps
    if not any(g["id"] == group_id for g in groups.of(run.slug, "invited")):
        raise Refused(f"You have no invitation to group #{group_id}.")
    groups.set_member(group_id, run.slug, "member")
    found = groups.get(group_id) or {"name": "the group"}
    events.record(run, "joined_group", f'{_me(run)} joined "{found["name"]}".',
                  data={"group": group_id, "reach": "members",
                        "members": groups.members(group_id)})  # fmt: skip
    return f"You are a member of {found['name']}."


async def leave_group(ctx: RunContext[TurnRun], group_id: int) -> str:
    """Leave a group.

    Args:
        group_id: The group's number.
    """
    run = ctx.deps
    found = _mine(run, group_id)
    groups.remove(group_id, run.slug)
    events.record(run, "left_group", f'{_me(run)} left "{found["name"]}".',
                  data={"group": group_id, "reach": "members",
                        "members": groups.members(group_id)})  # fmt: skip
    return f"You left {found['name']}."


async def group_say(ctx: RunContext[TurnRun], group_id: int, text: str) -> str:
    """Post a message in your group's private chat. Every member reads it.

    Args:
        group_id: The group's number.
        text: The message.
    """
    run = ctx.deps
    found = _mine(run, group_id)
    line = " ".join(text.split())[:400]
    if not line:
        raise Refused("Write something.")
    events.record(
        run, "group_said", f'[{found["name"]}] {_me(run)}: "{line}"', public=False,
        data={"group": group_id, "line": line, "reach": "members",
              "members": groups.members(group_id)},
    )  # fmt: skip
    return "Posted to the group."


async def my_groups(ctx: RunContext[TurnRun]) -> str:
    """Your groups, their members, and invitations waiting for you."""
    run = ctx.deps
    lines = [
        f"#{g['id']} {g['name']}: {g['purpose']} (members: "
        + ", ".join(agents.name_of(s).split()[0] for s in groups.members(g["id"])) + ")"
        for g in groups.of(run.slug)
    ]  # fmt: skip
    lines += [f"Invitation: #{g['id']} {g['name']}" for g in groups.of(run.slug, "invited")]
    return "\n".join(lines) or "You are in no group."


_MEMBER = frozenset({"group_member"})
TOOLS = (
    ToolDef(form_group, tier="place", places=frozenset({"square", "town_hall", "cafe"}),
            minutes=10),
    ToolDef(invite_to_group, tier="situational", needs=_MEMBER, minutes=2),
    ToolDef(join_group, tier="situational", needs=frozenset({"group_invited"}), minutes=1),
    ToolDef(leave_group, tier="situational", needs=_MEMBER, minutes=1),
    ToolDef(group_say, tier="situational", needs=_MEMBER, minutes=3),
    ToolDef(my_groups, tier="situational", needs=_MEMBER, minutes=0),
)  # fmt: skip
