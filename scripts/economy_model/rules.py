"""The model's rules: the game's own numbers, with the options of doc 34 laid on top.

The numbers come from ``app.defaults``, the item catalogue and the employment table, so the
model cannot drift from the game. The baseline is the game before doc 34: the numbers that
older saves keep (``numbers.OLD``); the options lay the new ones on top. The behaviour knobs
(shifts worked, how often a hungry villager manages to eat) are calibrated against two real
runs (doc 34, step 4a).
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace

from app import defaults
from app.fleet.runtime_service.functions.numbers import OLD
from app.world.item_service.functions import catalogue
from app.world.work_service.functions import employment

__all__ = [
    "BOAT_FOOD",
    "KETTLE_FOOD",
    "OPTIONS",
    "SLOTS",
    "Rules",
    "base_rules",
    "fullness_of",
    "price_of",
    "with_options",
]

# T1 (found by this model): the tax on a seller's takings is counted over the day. Rounded on
# each sale, a €3 meal at 10% pays no tax at all.
OPTIONS = ("boat_food", "O1", "O3", "O4", "O5", "O7", "O8", "O9", "O10", "O11", "O13", "O14",
           "T1")  # fmt: skip
BOAT_FOOD = {"flour": 10, "vegetables": 10, "fish": 6, "apple": 6}  # O6, a day
SLOTS = (8, 9, 10, 11, 13, 14, 15, 16)  # the eight shift hours (no work at lunch)
KETTLE_FOOD = ("bread", "apple", "fish", "stew", "soup", "vegetables")  # a meal uses one


def price_of(kind: str) -> int:
    return catalogue.ITEMS[kind].price


def fullness_of(kind: str) -> int:
    if kind == "flour":
        return catalogue.ITEMS["bread"].eat["fullness"]  # baked at home
    return catalogue.ITEMS[kind].eat.get("fullness", 0)


@dataclass(frozen=True)
class Rules:
    """One run's rules. Every field has the game's current value unless an option changes it."""

    name: str = "baseline"
    days: int = 30
    seed: int = 1
    shifts_per_day: int = 2  # calibrated: about 2 of 8 in the day-4 run (R2)
    eat_success: float = 0.5  # calibrated: 107 of 210 eat calls failed (R7)
    hunger_awake: int = 4
    hunger_asleep: int = 4
    meal_fullness: int = 40
    wage_guide: int = OLD["ECON_RULES"]["wage"]
    salary: int = defaults.ECON_RULES["salary"]
    role_salary: int = 8
    upkeep: int = defaults.ECON_RULES["upkeep"]
    meal_price: int = defaults.ECON_RULES["meal"]
    tax_rate: int = defaults.NATION["tax_rate"]
    import_duty: int = defaults.ECON_RULES["import_duty"]
    export_duty: int = defaults.ECON_RULES["export_duty"]
    boat_buys: int = defaults.ECON_RULES["boat_buys"]
    treasury: int = defaults.TREASURY_START
    start_cash: int = defaults.BODY["credits"]
    start_fullness: int = defaults.BODY["fullness"]
    kettle_stock: tuple = tuple(tuple(x) for x in OLD["KETTLE_STOCK"])
    market_stock: dict = field(default_factory=lambda: dict(defaults.MARKET_STOCK))
    manifest: dict = field(default_factory=lambda: {k: n for k, n in OLD["MANIFEST"].items() if n})
    farm_output: int = defaults.FARM_OUTPUT_PER_SHIFT
    produce: dict = field(default_factory=lambda: dict(employment.PRODUCE))
    kettle_buys: bool = False  # O3
    kettle_target: int = 35
    margin: float = 1.5  # O10: the Kettle's meal price is the ingredient cost plus this
    scarcity_prices: bool = False  # O10
    buy_orders: bool = False  # O13
    trader_restock: bool = False  # O4
    trader_float: int = 10
    public_works: bool = False  # O5
    reserve: int = 600
    hire_hands: bool = False  # O8
    hands_per_owner: int = 1
    contract_wage: int = OLD["STARTING_CONTRACTS"][0][3]  # Finch at the Kettle
    banker_wage: int = OLD["ECON_RULES"]["banker_wage"]
    governor: str = ""
    council: tuple = ()
    governor_salary: int = defaults.ECON_RULES["mayor_salary"]
    council_salary: int = defaults.ECON_RULES["councillor_salary"]
    basic_income: int = 0
    wealth_tax: tuple = (0, 0)  # (threshold, percent a day)
    state_jobs: bool = False
    meal_cap: int = 0
    bank_backed: bool = False  # plan 39: the Treasury pays the banker when the Bank cannot
    farm_animals: bool = False  # plan 39: the Farm's 3 goats and 6 hens, fed by Farm work
    season_days: int = 0  # plan 39: 0 is the year without seasons
    tax_fix: bool = False  # tax on a day's takings, not rounded away on each small sale


def base_rules(**changes) -> Rules:
    return replace(Rules(), **changes)


def with_options(rules: Rules, options: tuple[str, ...] | list[str]) -> Rules:
    """``rules`` with the doc 34 options switched on (O6 is ``boat_food``)."""
    on = set(options)
    unknown = on - set(OPTIONS)
    if unknown:
        raise ValueError(f"unknown options: {sorted(unknown)}")
    changes: dict = {}
    if "boat_food" in on:
        changes["manifest"] = {**rules.manifest, **BOAT_FOOD}
    if "O1" in on:  # the model's numbers: a public salary of €18 empties the Treasury
        changes |= {"wage_guide": 14, "role_salary": 14, "contract_wage": 14, "banker_wage": 12}
    if "O3" in on:
        changes |= {
            "kettle_buys": True,
            "kettle_stock": (("stew", 6), ("soup", 6), ("bread", 10), ("vegetables", 10)),
        }
    if "O4" in on:
        changes["trader_restock"] = True
    if "O5" in on:
        changes["public_works"] = True
    if "O7" in on:
        changes["hunger_asleep"] = 2
    if "O8" in on:
        changes["hire_hands"] = True
    success = rules.eat_success + 0.25 * ("O9" in on) + 0.15 * ("O14" in on)
    changes["eat_success"] = min(0.9, success)
    if "O10" in on:
        changes["scarcity_prices"] = True
    if "O11" in on:
        changes["shifts_per_day"] = 6  # blocks of up to 4 hours, broken by talk and needs
    if "O13" in on:
        changes["buy_orders"] = True
    if "T1" in on:
        changes["tax_fix"] = True
    label = "+".join(o for o in OPTIONS if o in on) or "baseline"
    return replace(rules, name=changes.pop("name", label), **changes)
