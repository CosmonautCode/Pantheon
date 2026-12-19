"""Build the nine layers for one turn and compose them into the system prompt (doc 07).

The world-facing parts (where, who, tools, recently, laws) come from the turn engine as text;
this module adds what the agent keeps: soul, people, memories and to-do, and cuts each layer to
its budget.
"""

from __future__ import annotations

from app.foundation.common_service import agents
from app.foundation.common_service.models.prompt_layers import (
    LAYER_ORDER,
    LAYER_TITLES,
    ComposedPrompt,
    LayerView,
    PromptLayers,
)
from app.foundation.common_service.text_budget import estimate_tokens, fit_lines
from app.foundation.database_service.repositories import bodies, journal
from app.mind.memory_service import get_memory_manager
from app.mind.relationship_service import get_relationship_manager
from app.mind.social_service.functions import rules

__all__ = ["BUDGETS", "SHARED", "build", "compose", "split"]

# The same for every villager: the system prompt. The rest goes in the turn's own message, so
# the engine reads the shared start (with the tool list after it) once and keeps it (plan 29).
SHARED = ("rules",)
BUDGETS = {"people": 400, "memories": 625, "recently": 700, "todo": 600}


def _soul(office: list[str]) -> str:
    me = agents.profile()
    body = bodies.get(me.slug)  # the house can change (doc 34: newcomers, sharing)
    number = body.home if body is not None else me.home
    home = f"You live in house {number}." if number else "You have no home."
    lines = [me.persona, f"You are {me.role}. {home}", *office]
    lines += [entry["text"] for entry in journal.soul()]
    return "\n".join(line for line in lines if line)


def _todo() -> list[str]:
    lines = []
    for item in journal.open_todos():
        label = {"intention": "You meant to", "promise": "Promise", "debt": "Debt"}.get(
            item["kind"], "To do"
        )
        lines.append(f"{label}: {item['text']} (#{item['id']})")
    return lines


async def build(
    *,
    where: str,
    who: str | None,
    who_slugs: set[str],
    tools: str,
    recently: list[str],
    laws: list[str],
    extra_todo: list[str],
    query: str,
    round_no: int,
    places: frozenset[str] | None = None,
    office: list[str] | None = None,
) -> PromptLayers:
    dropped: dict[str, int] = {}
    people, dropped["people"] = fit_lines(
        get_relationship_manager().people_lines(who_slugs), BUDGETS["people"]
    )
    found = await get_memory_manager().recall(query, limit=8, now_round=round_no)
    memories, dropped["memories"] = fit_lines(
        [get_memory_manager().describe(m) for m in found], BUDGETS["memories"]
    )
    recent, dropped["recently"] = fit_lines(recently, BUDGETS["recently"], keep="last")
    todo, dropped["todo"] = fit_lines(extra_todo + _todo(), BUDGETS["todo"])
    return PromptLayers(
        soul=_soul(office or []),
        rules=rules.rules_text(laws, places),
        tools=tools,
        where=where,
        who=who,
        people="\n".join(people) or None,
        memories="\n".join(memories) or None,
        recently="\n".join(recent) or "Nothing new.",
        todo="\n".join(todo) or None,
        dropped={k: v for k, v in dropped.items() if v},
    )


def compose(layers: PromptLayers) -> ComposedPrompt:
    views, blocks = [], []
    for key in LAYER_ORDER:
        text = getattr(layers, key)
        if not text:
            continue
        title = LAYER_TITLES[key]
        blocks.append(f"## {title}\n{text}")
        views.append(LayerView(key=key, title=title, text=text, tokens=estimate_tokens(text),
                               dropped=layers.dropped.get(key, 0)))  # fmt: skip
    return ComposedPrompt(text="\n\n".join(blocks), layers=views)


def split(composed: ComposedPrompt) -> tuple[str, str]:
    """``(shared, own)``: the shared layers and this villager's layers, each in layer order."""

    def join(views: list[LayerView]) -> str:
        return "\n\n".join(f"## {v.title}\n{v.text}" for v in views)

    shared = [v for v in composed.layers if v.key in SHARED]
    return join(shared), join([v for v in composed.layers if v.key not in SHARED])
