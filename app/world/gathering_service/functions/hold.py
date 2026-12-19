"""What an occasion leaves behind: a better mood, warmer ties, a memory, and a note of who did not
come."""

from __future__ import annotations

from collections.abc import Callable

from app.foundation.common_service import agents, seeded
from app.foundation.database_service.models import Body
from app.foundation.database_service.repositories import bodies, events, public, world_state
from app.mind.memory_service import get_memory_manager
from app.mind.relationship_service import get_relationship_manager
from app.world.economy_service import get_economy_manager
from app.world.gathering_service.functions.kinds import KINDS

__all__ = ["Outcome", "hold", "on_held"]

Outcome = Callable[[dict, list[Body], int], str]
_outcomes: dict[str, Outcome] = {}  # scene kind: what another domain makes of it (a verdict)

_CAME, _STAYED_AWAY = 3, -5  # what the hosts feel for a guest, and for one who would not come
_FOOD, _RICH = 3, 300  # euros a head for a feast, if the Treasury has this much
_PRIZE = 10


def on_held(scene: str, outcome: Outcome) -> None:
    """``outcome(event, there, round_no)`` runs when such a scene ends and returns its news."""
    _outcomes[scene] = outcome


def _first(slug: str) -> str:
    return agents.name_of(slug).split()[0]


def _ties(event: dict, there: list[Body], round_no: int) -> None:
    """The hosts remember who came, and who could have and did not."""
    relations, roles = get_relationship_manager(), event["roles"]
    hosts = [s for s in {event["leader"], *roles.get("hosts", [])}
             if (b := bodies.get(s)) is not None and not b.is_dead]  # fmt: skip
    for host in sorted(hosts):
        with agents.use(host):
            for body in there:
                if body.slug != host:
                    relations.apply(body.slug, 1, _CAME, kind="came", round_no=round_no,
                                    reason=f"came to {event['title']}")  # fmt: skip
            for slug, why in event.get("missing", {}).items():
                if slug != host and why == "absent":
                    relations.apply(slug, -1, _STAYED_AWAY, kind="stayed_away", round_no=round_no,
                                    reason=f"did not come to {event['title']}")  # fmt: skip


def _feast(there: list[Body]) -> str:
    """The Treasury buys food from the Mainland, if it is not poor."""
    economy, cost = get_economy_manager(), _FOOD * len(there)
    if not there or economy.treasury() < _RICH:
        return " Everyone brought what they had."
    economy.pay("treasury", "mainland", cost, "Food for a feast")
    for body in there:
        bodies.add_stats(body.slug, fullness=35)
    return f" The Treasury paid €{cost} for the food."


def _contest(event: dict, there: list[Body], round_no: int) -> str:
    """The best at fishing has the best chance, but anyone can win."""
    if not there:
        return ""
    rng = seeded.rng(world_state.get_int("seed", 7), round_no, "contest", event["id"])
    best = max(sorted(there, key=lambda b: b.slug),
               key=lambda b: b.skill("fishing") + rng.random() * 4)  # fmt: skip
    economy, prize = get_economy_manager(), ""
    if economy.treasury() >= _RICH:
        economy.pay("treasury", best.slug, _PRIZE, "A prize")
        prize = f" and takes the €{_PRIZE} prize"
    bodies.add_stats(best.slug, mood=10)
    return f" {best.first_name} wins{prize}."


def _told(event: dict, there: list[Body], extra: str) -> str:
    names = ", ".join(b.first_name for b in there) or "nobody"
    text = f'"{event["title"]}" took place. There: {names}.'
    missing = [f"{_first(s)} ({why})" for s, why in event.get("missing", {}).items()]
    if missing:
        text += f" Expected, but not there: {', '.join(missing)}."
    return text + extra


async def hold(event: dict, round_no: int) -> None:
    """Mark the event held. Everyone there enjoys and remembers it; the village hears of it."""
    public.set_event_status(event["id"], "held")
    kind = KINDS.get(event["scene"])
    there = [b for b in bodies.at_place(event["place"]) if b.status == "awake"]
    mood, social = (kind.mood, kind.social) if kind else (5, 10)
    for body in there:
        bodies.add_stats(body.slug, social=social, mood=mood)
    extra = ""
    if kind:
        if kind.ties:
            _ties(event, there, round_no)
        if event["scene"] in _outcomes:
            extra = _outcomes[event["scene"]](event, there, round_no)
        extra = _feast(there) if event["scene"] == "feast" else extra
        extra = _contest(event, there, round_no) if event["scene"] == "contest" else extra
        for body in there:
            others = [b.first_name for b in there if b.slug != body.slug][:6]
            with_them = f" with {', '.join(others)}" if others else ""
            with agents.use(body.slug):
                await get_memory_manager().remember(
                    f"I was at {event['title']}{with_them}.", round=round_no, kind="milestone"
                )
    events.append(round_no, "event_held", actor=event["leader"], place=event["place"],
                  text=_told(event, there, extra),
                  data={"reach": "village", "event": event["id"], "scene": event["scene"],
                        "there": [b.slug for b in there]})  # fmt: skip
