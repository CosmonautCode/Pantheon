"""The model's world: 17 villagers, hour by hour, for ``rules.days`` days.

One hour: the boat (06:00 to 09:00), the morning (07:00: upkeep, basic income, wealth tax,
hands and public works), hunger and health, eating, work, payroll (18:00), and a row of
figures at the end of each day.
"""

from __future__ import annotations

import random
from collections import Counter

from app import defaults
from app.world.work_service.functions import employment

from . import days, trade
from .ledger import BANK, TREASURY, Ledger
from .rules import Rules, fullness_of
from .villagers import make_villagers

__all__ = ["World", "run"]

ASLEEP = {22, 23, 0, 1, 2, 3, 4}
WINTER = 3
PUBLIC_FIELD = ("apple", "vegetables", "flour")  # O5: the common field, one a shift


class World:
    def __init__(self, rules: Rules):
        self.r = rules
        self.rng = random.Random(rules.seed)
        self.v = make_villagers(rules.start_cash, rules.start_fullness)
        bank = defaults.ECON_RULES["bank_capital"]
        self.ledger = Ledger(self.v, rules.treasury, bank, rules.tax_rate, rules.tax_fix)
        self.kettle: Counter = Counter(dict(rules.kettle_stock))
        self.stall: Counter = Counter(rules.market_stock)
        self.cargo: Counter = Counter()
        self.public_store: Counter = Counter()
        self.docked, self.boat_bought = False, 0
        self.contract_days = 14  # Finch at the Kettle (STARTING_CONTRACTS)
        self.slots: dict[str, set[int]] = {}
        self.rows: list[dict] = []
        self.season: int | None = None
        self.v_slug = ""  # whose goods the shift being worked makes
        self.wood, self.cold_nights = 0.0, Counter()
        self.kettle_empty_day: int | None = None
        self.farm_worked = False  # plan 39: the animals are fed when the Farm is worked

    # --- the hour ---------------------------------------------------------------------------

    def hour(self, day: int, h: int) -> None:
        days_in = self.r.season_days
        self.season = day // days_in % 4 if days_in else None
        if h == 20 and self.season == WINTER:
            self.heat()
        if h == 6 and self.r.farm_animals and self.farm_worked:  # plan 39: milk and eggs
            self.v["jonas"].food.update(milk=3, egg=3)
            self.farm_worked = False
        if h == 6:
            self.docked = True
            trade.dock(self)
        if h == 9:
            self.docked = False
            self.cargo.clear()
        if h == 7:
            days.morning(self, day)
        trade.restock_kettle(self, h)
        if self.docked or self.r.buy_orders:
            trade.sell_surplus(self)
        for v in self.living():
            self.body(v, day, h)
            if h not in ASLEEP and v.fullness < 40 and self.rng.random() < self.r.eat_success:
                self.eat(v, h)
            if h in self.slots.get(v.slug, ()) and v.fullness >= 15:
                self.work(v)
        if h == 18:
            self.payroll()
        if h == 23:
            days.night(self, day)

    def harvest(self, place: str, count: int) -> int:
        """What the season leaves of a shift's goods. A producer whose field is bare cuts wood."""
        if self.season is None:
            return count
        share = count * defaults.SEASON_YIELD[place][self.season]
        if place == "farm" and self.season == WINTER:
            self.sell_wood(self.v_slug, defaults.FIREWOOD["shift"])
        whole = int(share)
        return whole + (self.rng.random() < share - whole)

    def sell_wood(self, seller: str, count: int) -> None:
        """The Treasury buys wood for the village pile, at half its price, until it is full."""
        bought = min(count, max(0, defaults.FIREWOOD["pile"] - int(self.wood)))
        self.wood += bought
        self.ledger.pay(TREASURY, seller, bought * defaults.FIREWOOD["price"] / 2)

    def heat(self) -> None:
        """Winter: each villager's share of a fire, a day: wood from the pile, paid for."""
        need = 24 / defaults.FIREWOOD["burn"] / 1.5  # about three live in two houses
        for v in self.living():
            price = need * defaults.FIREWOOD["price"]
            if v.cash < 10:  # the poor gather their own
                continue
            if self.wood < need:
                self.cold_nights[v.slug] += 1
                continue
            self.wood -= need
            self.ledger.pay(v.slug, TREASURY, price)

    def open(self, place: str) -> bool:
        """A shop serves only while its owner lives (or the state runs it)."""
        return self.r.state_jobs or self.v[trade.OWNERS[place]].alive

    def living(self) -> list:
        return [v for v in self.v.values() if v.alive]

    def body(self, v, day: int, h: int) -> None:
        asleep = h in ASLEEP
        hunger = self.r.hunger_asleep if asleep else self.r.hunger_awake
        v.fullness = max(0.0, v.fullness - hunger)
        if v.fullness <= 0:
            v.health -= 3
        elif asleep:
            v.health = min(100.0, v.health + 3)
        if v.health <= 0:
            v.alive, v.died_day = False, day

    # --- eating -----------------------------------------------------------------------------

    def eat(self, v, h: int) -> None:
        """The best fullness for the euro the villager can reach and pay for."""
        own = [k for k, n in v.food.items() if n > 0 and fullness_of(k) > 0]
        if own:
            kind = max(own, key=fullness_of)
            v.food[kind] -= 1
            v.fullness = min(100.0, v.fullness + fullness_of(kind))
            return
        choices = []
        if 6 <= h < 20 and sum(self.kettle.values()) > 0 and self.open("cafe"):
            cook = v.slug == trade.owner(self, "cafe")
            choices.append((0 if cook else trade.meal_price(self), self.r.meal_fullness, "meal"))
        if 7 <= h < 22 and self.open("market"):
            mine = v.slug == trade.owner(self, "market")  # the trader eats from his own stall
            choices += [
                (0 if mine else trade.stall_price(self, k), fullness_of(k), k)
                for k in self.stall
                if self.stall[k] > 0 and fullness_of(k) > 0
            ]
        if self.docked:
            choices += [
                (trade.boat_price(self, k), fullness_of(k), "boat:" + k)
                for k in self.cargo
                if self.cargo[k] > 0 and fullness_of(k) > 0
            ]
        choices = [c for c in choices if c[0] <= v.cash]
        if not choices:
            return
        price, gain, what = max(choices, key=lambda c: (c[1] / max(c[0], 0.01), c[1]))
        if what == "meal":
            trade.serve_meal(self)
            self.ledger.sale(v.slug, trade.owner(self, "cafe"), price)
        elif what.startswith("boat:"):
            trade._buy_from(self, "boat", what[5:], v.slug, price)
        else:
            trade._buy_from(self, "stall", what, v.slug, price)
        v.fullness = min(100.0, v.fullness + gain)

    # --- work and pay -----------------------------------------------------------------------

    def work(self, v) -> None:
        if v.job == "none" and not v.employer:
            return
        if v.job == "worker" and self.contract_days <= 0 and not v.employer:
            return
        v.shifts += 1
        self.v_slug = v.employer if v.employer not in ("", TREASURY) else v.slug
        place = "field" if v.employer == TREASURY else v.place
        if v.employer and v.employer != TREASURY:
            place = self.v[v.employer].place
        if place == "farm":
            self.farm_worked = True
        if place == "field":
            if self.season == WINTER:  # nothing grows: public works cut wood
                self.wood += defaults.FIREWOOD["shift"]
            else:
                self.public_store[PUBLIC_FIELD[v.shifts % 3]] += 1
        elif place in ("farm", "port"):
            owner = v.employer or v.slug
            goods = employment.goods_for(place, v.shifts)
            count = self.r.farm_output if place == "farm" else 1
            count = self.harvest(place, count)
            store = self.public_store if self.r.state_jobs else self.v[owner].food
            store[goods] = store.get(goods, 0) + count
            self.ledger.flows["food_made"] += count

    def _wage(self, payer: str, v, full: float) -> None:
        pay = round(full * v.shifts / defaults.FULL_DAY)
        paid = self.ledger.sale(payer, v.slug, pay)
        v.earned += paid
        if payer == TREASURY:
            self.ledger.flows["works" if v.employer == TREASURY else "salaries"] += paid

    def payroll(self) -> None:
        r, state = self.r, self.r.state_jobs
        for v in self.living():
            if v.employer == TREASURY:
                self._wage(TREASURY, v, r.salary)
            elif v.employer:
                self._wage(v.employer, v, r.wage_guide)
            elif v.job == "public" or (
                state and v.job in ("producer", "kettle", "trader", "banker")
            ):
                self._wage(TREASURY, v, r.salary)
            elif v.job == "role":
                self._wage(TREASURY, v, r.role_salary)
            elif v.job == "banker":
                full = self.r.banker_wage
                short = self.ledger.balance(BANK) < full and self.r.bank_backed
                self._wage(TREASURY if short else BANK, v, full)
            elif v.job == "worker" and self.contract_days > 0:
                payer, full = (TREASURY, r.salary) if state else ("tilly", r.contract_wage)
                self._wage(payer, v, full)
        for slug, full in [(r.governor, r.governor_salary)] + [
            (c, r.council_salary) for c in r.council
        ]:
            if slug and self.v[slug].alive:
                self.v[slug].earned += self.ledger.sale(TREASURY, slug, full)


def run(rules: Rules) -> World:
    """Plays ``rules.days`` days from 06:00 on day 0. Returns the world with its rows."""
    world = World(rules)
    for day in range(rules.days):
        for h in range(6 if day == 0 else 0, 24):
            world.hour(day, h)
    return world
