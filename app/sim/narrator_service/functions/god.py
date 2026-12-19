"""God tools for the Overseer (the Desk): money in and out, nudges, thoughts, announcements,
prices, closures and gifts. Every act is a logged event, and the villagers it touches learn
of it in the words the Overseer chooses (or plain default words).
"""

from __future__ import annotations

from app.foundation.common_service import agents
from app.foundation.database_service.models import STATS
from app.foundation.database_service.repositories import (
    bodies,
    events,
    items,
    public,
    town,
)
from app.sim.narrator_service.functions import god_disasters, god_jobs, god_world, mortality
from app.sim.turn_service import get_turn_manager
from app.world.economy_service import get_economy_manager
from app.world.map_service import get_map_manager
from app.world.village_service import get_village_manager

__all__ = ["ACTIONS", "act", "broadcast"]

ANNOUNCE_STYLES = ("overseer", "notice", "newspaper")


def _who(agent: str | None) -> list[str]:
    living = [b.slug for b in bodies.living()]
    if not agent:
        return living
    slug = agents.slug_for(agent)
    if slug is None or slug not in living:
        raise ValueError(f"no living villager called {agent}")
    return [slug]


def _tell(round_no: int, kind: str, text: str, slugs: list[str], data: dict | None = None) -> int:
    everyone = len(slugs) > 1
    return events.append(
        round_no,
        kind,
        actor="overseer",
        target=None if everyone else slugs[0],
        public=everyone,
        text=text,
        data={**(data or {}), **({"reach": "village"} if everyone else {})},
    )


def money(round_no: int, amount: int, agent: str | None, message: str, treasury: bool) -> int:
    """Give (or with a negative amount, take) cash. ``treasury``: through the Treasury."""
    slugs, economy = _who(agent), get_economy_manager()
    if amount == 0:
        raise ValueError("amount must not be 0")
    if treasury and amount > 0 and economy.treasury() < amount * len(slugs):
        raise ValueError("the Treasury cannot pay that")
    for slug in slugs:
        if amount > 0:  # from the Treasury, or else a gift from the Mainland (counted as such)
            economy.pay("treasury" if treasury else "mainland", slug, amount, "Themis")
        else:
            taken = min(-amount, bodies.get(slug).credits)
            if taken:
                if treasury:
                    economy.pay(slug, "treasury", taken, "Themis")
                else:
                    economy.pay(slug, "mainland", taken, "Themis")
    verb = f"gains €{amount}" if amount > 0 else f"loses €{-amount}"
    default = f"As if by the will of Themis, {'everyone' if len(slugs) > 1 else 'you'} {verb}."
    return _tell(round_no, "overseer_money", message or default, slugs, {"amount": amount})


def influence(round_no: int, agent: str | None, stat: str, amount: int, message: str) -> int:
    if stat not in STATS:
        raise ValueError(f"stat must be one of {', '.join(STATS)}")
    slugs = _who(agent)
    for slug in slugs:
        bodies.add_stats(slug, **{stat: amount})
    mortality.die_if_spent(slugs, round_no)
    word = "rises" if amount > 0 else "falls"
    default = f"Something in the air: your {stat} {word}."
    return _tell(
        round_no, "overseer_influence", message or default, slugs, {"stat": stat, "amount": amount}
    )


def thought(round_no: int, agent: str | None, message: str) -> int:
    if not message.strip():
        raise ValueError("write the thought")
    slugs = _who(agent)
    for slug in slugs:
        events.append(
            round_no,
            "overseer_thought",
            actor="overseer",
            target=slug,
            public=False,
            text=f"A thought comes to you, clear as a bell: {message.strip()}",
        )
    return len(slugs)


def announce(round_no: int, message: str, style: str) -> int:
    if not message.strip():
        raise ValueError("write the announcement")
    if style not in ANNOUNCE_STYLES:
        raise ValueError(f"style must be one of {', '.join(ANNOUNCE_STYLES)}")
    text = message.strip()[:600]
    if style == "notice":
        town.add_notice("overseer", text, round_no)
        return events.append(
            round_no,
            "notice_posted",
            actor="overseer",
            place="square",
            text=f'A notice appears on the board: "{text}"',
            data={"reach": "village"},
        )
    if style == "newspaper":
        paper = public.newspaper()
        day = paper["day"] if paper else 1
        public.save_newspaper(
            day, f"STOP PRESS: {text}\n\n{paper['text'] if paper else ''}", round_no
        )
        return events.append(
            round_no,
            "newspaper",
            actor="printer",
            place="press",
            text=f"A late edition is out: {text}",
            data={"reach": "village"},
        )
    return events.append(
        round_no,
        "overseer_message",
        actor="overseer",
        place="terminal",
        text=f'The statue of Themis speaks, and everyone hears it: "{text}"',
        data={"reach": "village"},
    )


def set_price(round_no: int, key: str, factor: float, message: str) -> int:
    get_village_manager().set_price_factor(key, factor)
    what = "all prices" if key == "all" else ("wages" if key == "wage" else f"the price of {key}")
    default = f"Overnight, {what} changed (now {factor:g} times the usual)."
    return events.append(
        round_no,
        "price_change",
        actor="overseer",
        place="market",
        text=message or default,
        data={"reach": "village", "key": key, "factor": factor},
    )


def close_place(round_no: int, place: str, hours: int, message: str) -> int:
    key = get_map_manager().resolve(place)
    if key is None:
        raise ValueError(f"no place called {place}")
    get_village_manager().close_for(key, round_no + max(0, hours))
    name = get_map_manager().place(key).name
    default = f"{name.capitalize()} is closed for {hours} hours." if hours else f"{name} reopens."
    return events.append(
        round_no,
        "place_closed" if hours else "place_opened",
        actor="overseer",
        place=key,
        text=message or default,
        data={"reach": "village"},
    )


def gift(round_no: int, agent: str | None, item: str, count: int, message: str) -> int:
    slugs = _who(agent)
    for slug in slugs:
        for _ in range(max(1, min(10, count))):
            items.add(item, slug)
    default = f"A parcel appears at your feet: {count} {item}."
    return _tell(round_no, "overseer_gift", message or default, slugs, {"item": item})


ACTIONS = (
    "money",
    "influence",
    "thought",
    "announce",
    "set_price",
    "close_place",
    "gift",
    *god_world.ACTIONS,
    *god_disasters.ACTIONS,
    *mortality.ACTIONS,
    *god_jobs.ACTIONS,
)


def act(action: str, **params: object) -> int:
    if action not in ACTIONS:
        raise ValueError(f"action must be one of {', '.join(ACTIONS)}")
    round_no = get_village_manager().current_round()
    handler = (getattr(god_world, action, None) or getattr(god_disasters, action, None)
               or getattr(mortality, action, None) or getattr(god_jobs, action, None)
               or globals()[action])  # fmt: skip
    found = handler(round_no, **params)
    broadcast()
    get_turn_manager().check_ending(round_no)  # the act may have taken the last villager
    return found


def broadcast() -> None:
    """Doc 35: what the Overseer's act made happen goes to the villagers who see it and down the
    live stream at once (a helicopter landing, a fire, a building), not at the next hour."""
    get_turn_manager().deliver()
