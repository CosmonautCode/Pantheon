"""What the Story Director can play: sparks for a quiet village and relief for a suffering one. A
written list, with conditions. Each makes something real happen: money, a price, a roof, a secret.

An act returns the line for the log, or ``None`` when it does not fit the village now.
"""

from __future__ import annotations

import random
from collections.abc import Callable
from dataclasses import dataclass

from app.foundation.common_service import agents
from app.foundation.database_service.repositories import bodies, events, world_state
from app.sim.ambition_service import get_ambition_manager
from app.sim.narrator_service.functions import world_events
from app.sim.rumour_service import get_rumour_manager
from app.world.disaster_service import get_disaster_manager
from app.world.economy_service import get_economy_manager
from app.world.gathering_service import get_gathering_manager
from app.world.map_service import get_map_manager
from app.world.village_service import get_village_manager

__all__ = ["RELIEF", "SPARKS", "Act", "end_trades"]

_TRADED = ("olive_oil", "chair", "lantern", "toolkit", "painting")  # at €1 half more is nothing
_LEAK_AT = ("library", "cafe", "workshop", "town_hall", "press", "tavern", "clinic")


@dataclass(frozen=True)
class Act:
    key: str
    wait: int  # hours before it may be played again
    play: Callable[[random.Random, int], str | None]
    dramatic: bool = False  # only in a dramatic village


def _people() -> list:
    return sorted((b for b in bodies.living() if b.status == "awake"
                   and not agents.is_player(b.slug)), key=lambda b: b.slug)  # fmt: skip


def _tell(round_no: int, kind: str, text: str, **more: object) -> None:
    data = {"reach": "village"} if more.get("public", True) else {}
    events.append(round_no, kind, actor="overseer", text=text, data=data, **more)


def _wallet(rng: random.Random, round_no: int) -> str | None:
    """Someone loses money and someone else finds it, and knows whose it is."""
    people = _people()
    losers = [b for b in people if b.credits >= 15]
    if len(people) < 2 or not losers:
        return None
    loser = rng.choice(losers)
    finder = rng.choice([b for b in people if b.slug != loser.slug])
    amount = min(40, loser.credits // 2)
    get_economy_manager().pay(loser.slug, finder.slug, amount, "A lost wallet")
    _tell(round_no, "world_wallet", target=finder.slug, public=False,
          text=f"You found a wallet with €{amount} on the path. The name inside is {loser.name}. "
          "Nobody saw you pick it up.")  # fmt: skip
    _tell(
        round_no,
        "world_wallet",
        target=loser.slug,
        public=False,
        text=f"Your wallet is gone, with €{amount} in it. You must have dropped it somewhere.",
    )
    return f"{loser.first_name} lost €{amount} and {finder.first_name} found it"


def _trader(rng: random.Random, round_no: int) -> str | None:
    """A trader who wants one thing only: its price goes up for a day."""
    village = get_village_manager()
    free = [k for k in _TRADED if k not in village.price_factors()]
    if not free or world_state.get("trader_wants"):
        return None
    kind = rng.choice(free)
    village.set_price_factor(kind, 1.5)
    world_state.set_value("trader_wants", f"{kind}:{round_no + 24}")
    goods = kind.replace("_", " ")
    _tell(round_no, "world_trader", f"A trader on the pier wants nothing but {goods}, and the "
          "price is up by half. They sail in a day.", place="port")  # fmt: skip
    return f"a trader wants {goods}"


def end_trades(round_no: int) -> None:
    """The trader of ``_trader`` sails, and the price is as it was."""
    kind, _, until = (world_state.get("trader_wants") or "").partition(":")
    if kind and round_no >= int(until):
        get_village_manager().set_price_factor(kind, 1.0)
        world_state.set_value("trader_wants", "")


def _secret(_rng: random.Random, round_no: int) -> str | None:
    slug = get_rumour_manager().leak(round_no)
    return f"{agents.name_of(slug)} came upon a secret" if slug else None


def _roof(rng: random.Random, round_no: int) -> str | None:
    village, maps = get_village_manager(), get_map_manager()
    sound = [p for p in _LEAK_AT if maps.exists(p) and village.condition(p) >= 60]
    if not sound:
        return None
    place = rng.choice(sound)
    village.change_condition(place, -25)
    name = maps.place(place).name
    _tell(round_no, "world_leak", f"The roof of {name} gave way in the night. It needs repair.",
          place=place)  # fmt: skip
    return f"the roof of {name} leaks"


def _rats(rng: random.Random, round_no: int) -> str | None:
    """Only in good times: rats get at the Market's food."""
    village = get_village_manager()
    stock = village.market_stock()
    plenty = [k for k in ("bread", "vegetables", "fish", "apple") if stock.get(k, 0) >= 8]
    if not plenty:
        return None
    kind = rng.choice(plenty)
    lost = stock[kind] // 3
    village.set_market_stock({**stock, kind: stock[kind] - lost})
    _tell(round_no, "world_rats", f"Rats got into the Market and spoiled {lost} {kind}.",
          place="market")  # fmt: skip
    return f"rats spoiled {lost} {kind}"


def _storm(_rng: random.Random, round_no: int) -> str | None:
    maps = get_map_manager()
    if maps.weather(get_village_manager().seed(), round_no) == "storm":
        return None
    maps.set_weather("storm", round_no + 2, 6)
    _tell(round_no, "world_storm", "The sky over the sea turns black. A storm comes in two hours.")
    return "a storm is coming"


def _letter(rng: random.Random, round_no: int) -> str | None:
    """A letter from the Mainland: a small inheritance, or an old bill."""
    people = _people()
    if not people:
        return None
    body, good = rng.choice(people), rng.random() < 0.5
    if good:
        get_economy_manager().pay("mainland", body.slug, 30, "An inheritance")
        text = "A letter from the Mainland: an aunt you hardly knew left you €30."
    else:
        get_economy_manager().add_debt(body.slug, 20)
        text = ("A letter from the Mainland: an old bill in your name, €20. The Treasury pays it "
                "for now, and you owe the Treasury.")  # fmt: skip
        get_economy_manager().pay("treasury", "mainland", 20, "An old bill")
    _tell(round_no, "world_letter", text, target=body.slug, public=False)
    return f"{body.first_name} had a letter: {'€30 left to them' if good else 'a bill of €20'}"


def _debate(rng: random.Random, round_no: int) -> str | None:
    """Two who stand in each other's way have it out in public."""
    living = {b.slug for b in _people()}
    pairs = [p for p in get_ambition_manager().clashes() if set(p) <= living]
    if not pairs:
        return None
    pair = list(rng.choice(pairs))
    booked = get_gathering_manager().book("debate", round_no, about=pair, hosts=pair,
                                          leader=pair[0])  # fmt: skip
    names = " and ".join(agents.name_of(s).split()[0] for s in pair)
    return f"{names} will debate" if booked else None


def _occasion(scene: str, leads: str) -> Callable[[random.Random, int], str | None]:
    """A feast or a contest, led by whoever runs ``leads``, else by whoever is closest to hand."""

    def play(rng: random.Random, round_no: int) -> str | None:
        people = [b.slug for b in _people()]
        if len(people) < 3:
            return None
        keeper = get_economy_manager().shop_owner(leads)
        leader = keeper if keeper in people else rng.choice(people)
        booked = get_gathering_manager().book(scene, round_no, about=[leader], hosts=[leader],
                                              leader=leader)  # fmt: skip
        return f"a {scene} is planned" if booked else None

    return play


def _world(kind: str) -> Callable[[random.Random, int], str | None]:
    def play(_rng: random.Random, round_no: int) -> str | None:
        return kind.replace("_", " ") if world_events.trigger(kind, round_no) else None

    return play


def _fire(_rng: random.Random, round_no: int) -> str | None:
    return None if get_disaster_manager().fires() else _world("fire")(_rng, round_no)


def _healer(_rng: random.Random, round_no: int) -> str | None:
    sick = [b for b in bodies.living() if b.sick]
    if not sick:
        return None
    for body in sick:
        bodies.update(body.slug, sick=False)
        bodies.add_stats(body.slug, health=20)
    _tell(round_no, "world_healer", "A healer came over on a fishing boat and saw to the sick.")
    return f"a healer treated {len(sick)}"


def _aid(_rng: random.Random, round_no: int) -> str | None:
    if get_economy_manager().treasury() >= 300:
        return None
    get_economy_manager().pay("mainland", "treasury", 150, "A collection on the Mainland")
    _tell(round_no, "world_collection", "The Mainland heard how hard things are here. A "
          "collection of €150 reached the Treasury.")  # fmt: skip
    return "the Mainland sent €150"


SPARKS = (
    Act("wallet", 120, _wallet), Act("trader", 96, _trader), Act("secret", 48, _secret),
    Act("roof", 96, _roof), Act("rats", 120, _rats), Act("storm", 96, _storm),
    Act("letter", 72, _letter), Act("debate", 120, _debate),
    Act("contest", 144, _occasion("contest", "market")),
    Act("sickness", 144, _world("sickness")), Act("glitch", 240, _world("glitch")),
    Act("shortage", 120, _world("shortage"), dramatic=True),
    Act("fire", 96, _fire, dramatic=True),
)  # fmt: skip
RELIEF = (
    Act("healer", 48, _healer), Act("aid", 72, _aid), Act("bounty", 72, _world("bounty")),
    Act("feast", 72, _occasion("feast", "tavern")), Act("festival", 72, _world("festival")),
)  # fmt: skip
