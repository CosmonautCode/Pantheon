"""Every starting value and tuning knob of the simulation: the factory values.

Each simulation stores its own values in its database (``sim_settings``), chosen on the New
simulation screen; ``defaults.NAME`` returns the open simulation's value, or the factory value
below when the simulation has not set it. ``FACTORY`` holds the factory values; what each one means
(group, label, help, whether it can change in a running world) is described in
``app/foundation/sim_settings_service/functions/descriptions.py``.

``config.py`` holds process settings (keys, ports, model, pacing from the environment); this
file holds the world's balance: what a new world starts with, and the rules it runs by. The
modules that use a value read it from here, so changing a number here changes the game.

Many values are *fallbacks*: a world saves the Overseer's changes in ``world_state`` (for
example the economy rules set on the Economy tab), and a saved value wins over the default
here. Changing a default affects new worlds, and any world that never saved that value.
"""

from __future__ import annotations

import copy
from collections.abc import Callable
from typing import Any

__all__ = [
    "ANIMALS", "BACKPACK_CAPACITY", "BANK_BAN_HOURS", "BANK_DEFAULT_GRACE", "BANK_GARNISH",
    "BANK_LOW_STANDING", "BED_REST", "BODY", "BUSINESSES", "CALENDAR", "CARRY_LIMIT",
    "CONDITION_START_RANGE", "CRIMES", "DAMP_HOUSE", "DEBT_BANK_DAYS", "DEBT_WARN_DAYS",
    "DIRECTOR", "ECON_RULES", "FAINT_REST", "FARM_OUTPUT_PER_SHIFT", "FIREWOOD", "FIRE_CHANCE",
    "FIRST_SEASON", "FISH_CHANCE", "FULL_DAY", "GOLF_LESSON_FEE", "HARVEST_BASE", "HUNGER",
    "JURY_TRIALS", "KETTLE_LOW", "KETTLE_STOCK", "LOW_ENERGY", "LUNCH_HOUR", "MANIFEST",
    "MARKET_SCARCE", "MARKET_STOCK", "MAX_SHIFTS", "MAX_SOLO_SPEND", "MAX_SOLO_TAX", "NATION",
    "NEIGHBOUR", "NIGHT_TALK_ENERGY", "OVERGROWTH", "OVERTIME", "PRICES", "PUBLIC_ROLES",
    "PUBLIC_WORKS_RESERVE", "QUIET_SHOP_HOURS", "SALARY_HOUR", "SEASON_DAYS", "SEASON_YIELD",
    "SELL_HINT_AT", "SHIFT_ENERGY", "SHIFT_OUTPUT", "SICK_LEAVE_HOURS", "SICK_LEAVE_PENALTY",
    "SKILL_MAX_LEVEL", "SKILL_XP_PER_LEVEL", "SLEEP_RULES", "STARTING_CONTRACTS",
    "STARTING_COUNCIL", "STARTING_FOOD", "STARTING_KEEPERS", "STARTING_KIT", "STARTING_LAWS",
    "STARTING_OFFICES", "STARTING_REGIME", "STARTING_TIES", "STOCK_TOPUP", "TAVERN_DRINKS",
    "TAVERN_STOCK", "TIRED_ENERGY", "TREASURY_START", "TURN_LANES", "TURN_MODE", "UPKEEP_HOUR",
    "VOTE_RULES", "WAGE_FALLBACK", "WEAR_FLOOR", "WORKSHOP_FINISHED", "WORK_FROM", "WORK_TO",
    "ZERO_ENERGY_FADE",
]  # fmt: skip

# --- A new world -----------------------------------------------------------------------------

TREASURY_START = 2000  # the Treasury's cash when the world begins (doc 35: was 1000)
NATION = {"id": "halden", "name": "Lemonos Republic", "kind": "island republic", "tax_rate": 10,
          "flag": "#2b8fd6"}  # fmt: skip
# Every villager's body when they arrive (Body model defaults).
BODY = {"health": 100, "energy": 80, "fullness": 70, "mood": 60, "social": 60, "credits": 20}
STARTING_FOOD = ("bread", "apple")  # everyone carries these on arrival
STARTING_KIT = {  # a villager's own things on arrival
    "jonas": ("backpack",),
    "rosa": ("backpack",),
    "moba": ("golf_club",),
}
# Ties that exist before the world starts: (a, b, trust, feeling, romance), both ways.
STARTING_TIES = (("finch", "kodi", 90, 90, 90), ("waffles", "finch", 75, 75, 0),
                 ("moba", "finch", 75, 75, 0), ("waffles", "kodi", 75, 75, 0),
                 ("waffles", "moba", 75, 75, 0), ("crash", "moba", 90, 90, 95),
                 ("crash", "waffles", 80, 75, 0),
                 ("crash", "kodi", 75, 75, 0), ("crash", "finch", 75, 75, 0))  # fmt: skip
# The Market trader's stall on day one, and what the supply boat brings each morning.
# Sized for 19 villagers (about half as much again as for 15).
MARKET_STOCK = {"flour": 12, "vegetables": 12, "construction_material": 4, "bread": 12,
                "apple": 12, "fish": 8, "tea": 6, "medicine": 2, "book": 2, "parts": 4,
                "flowers": 3, "backpack": 1, "lighter": 3, "bucket": 4}  # fmt: skip
# Doc 34: the boat brings food too (the island makes too little). Older saves keep their cargo.
MANIFEST = {"tea": 8, "medicine": 6, "book": 1, "construction_material": 3, "parts": 2,
            "flour": 10, "vegetables": 10, "fish": 6, "apple": 6}  # fmt: skip
MARKET_SCARCE = 2  # at or below this many on the stall, prices rise by half
# The Kettle's shelf on day one (older worlds are topped up to this once). Doc 34: about a day
# of meals; the cook buys what she cooks with.
KETTLE_STOCK = (("stew", 6), ("soup", 6), ("bread", 10), ("vegetables", 10))
# Doc 35: the Anchor serves food too. Older saves get no Tavern stock.
TAVERN_STOCK = (("stew", 4), ("bread", 6))
TAVERN_DRINKS = 24  # drinks behind a full bar at the Anchor; a shift there puts more out
# How a round plays (plan 31): "turns" one villager at a time, "dynamic" villagers at
# different places at the same time.
TURN_MODE = "turns"
TURN_LANES = 2  # dynamic mode: villagers who may act at the same time (1 to 8)
STOCK_TOPUP = 2  # older worlds are topped up once to the stock above (raise to top up again)
QUIET_SHOP_HOURS = 6  # a shopkeeper with no sale in this many open hours is told to advertise
CONDITION_START_RANGE = (85, 100)  # each building starts somewhere in here, per world seed

# --- Rules the Overseer can change in the running world (these are the fallbacks) ----------

ECON_RULES = {
    "wage": 14,  # a guide for hiring wages (doc 34: the economy model's figure)
    "meal": 3,  # a hot meal at the Kettle
    "upkeep": 2,  # each villager's house, a day, to the Treasury
    "salary": 15,  # a public servant, a day, from the Treasury (for a full 8-shift day)
    "public_jobs": ["clinic", "watch_house", "graveyard", "library"],
    "mayor_salary": 10,
    "councillor_salary": 5,
    "bank_capital": 200,  # the Bank's own money when it opens
    "banker_wage": 12,  # paid to the banker each day from the Bank's reserve
    "loan_interest": 20,  # percent, added when a loan is made (was 10: the Bank pays its banker)
    "max_loan": 100,
    "lend_share": 0.5,  # most of its reserve the Bank may have out on loan
    "savings_rate": 1,  # percent a day on savings
    "import_duty": 10,  # percent customs on goods bought from the boat
    "export_duty": 10,  # percent on goods sold to the boat (doc 35: was 5)
    "stall_fee": 1,  # paid to the Market trader by anyone who lists goods at the Market
    "boat_buys": 30,  # most items the boat buys from the island a day (doc 35: was 12)
    "paper_price": 1,  # a reader pays the Press this for the morning paper
    "gig_fee": 5,  # the Treasury pays a performer at each calendar event
}
# Villagers with a public role and no workplace of their own: their salary a full day, and
# where they work. They are paid like other public servants, by the share of the day worked.
PUBLIC_ROLES = {
    "kodi": {"place": "workshop", "salary": 14, "title": "island maintenance electrician"},
    "waffles": {"place": "town_hall", "salary": 14, "title": "treasurer and clerk"},
    "moba": {"place": "park", "salary": 14, "title": "Park groundskeeper"},
    "crash": {"place": "workshop", "salary": 14, "title": "island engineer"},
}
# Jobs that exist when a world starts: (employer, worker, place, daily wage, days).
# The keeper of a place on day one, when more than one villager starts there.
STARTING_KEEPERS = {"workshop": "kodi"}
STARTING_CONTRACTS: tuple = ()  # plan 37: Finch is the Kettle's staff, not on a contract
# Filled once, when vacant ("" none). Rex is the constable from day one (2026-12-18).
STARTING_OFFICES = {"mayor": "", "treasurer": "waffles", "constable": "rex"}
STARTING_COUNCIL: list[str] = []  # up to two councillors on day one
# Laws in force on day one: a text, or {"kind", "text", "details"} of any law kind (doc 34).
STARTING_LAWS: list = []
STARTING_REGIME = "democracy"  # democracy, emergency rule or dictatorship (doc 34 presets)
GOLF_LESSON_FEE = 3  # what a pupil pays Moba for a lesson in the Park
KETTLE_LOW = 8  # when the Kettle's shelf holds fewer items, the cook is told to restock
SELL_HINT_AT = 3  # holding this many of a sellable good prompts a "where to sell" line
VOTE_RULES = {
    "open_hours": 24, "pass_share": 0.5, "reminders": True,
    "term_days": 7,  # the governor's term; an election opens when it ends (democracy only)
    "decrees_allowed": True,  # the governor may declare a dictatorship alone
    "petition_share": 0.5,  # more than this share of the living signing restores democracy
    "mandatory": True,  # everyone must vote yes, no or abstain
    "absence_fine": 2,  # euros to the Treasury for not voting by the close
}  # fmt: skip
SLEEP_RULES = {"bed_from": 22, "bed_to": 5, "faint_wake": 40}
HUNGER = {"awake": 4, "asleep": 2}  # fullness lost an hour (doc 34, O7: less while asleep)
PUBLIC_WORKS_RESERVE = 600  # above this, the Treasury pays for public works (doc 34, O5)
MAX_SOLO_TAX, MAX_SOLO_SPEND = 10, 20  # what the governor may do alone

# --- Work and pay ----------------------------------------------------------------------------

SHIFT_ENERGY, MAX_SHIFTS, TIRED_ENERGY = 2, 8, 20  # a shift's cost, a day's cap, too tired below
LUNCH_HOUR = 12  # nobody works from 12:00 to 13:00
WORK_FROM, WORK_TO, OVERTIME = 8, 17, 1.25  # normal hours; outside them a shift pays 25% more
FULL_DAY = 8  # shifts in a full working day; pay is for the share of it worked
WAGE_FALLBACK = 5
FARM_OUTPUT_PER_SHIFT = 6  # of the rotating crop (doc 35: was 4)
HARVEST_BASE = 6  # apples picked, plus Farming skill (doc 35: was 4)
# Doc 35: goods a shift makes elsewhere (1 where not listed). Workshop +1 with Crafting 2.
SHIFT_OUTPUT = {"port": 2, "olive_grove": 2, "workshop": 2, "tavern": 6}  # tavern: drinks
FISH_CHANCE = 0.65  # a rod off the pier catches a fish this often (doc 35: was 0.5)
WORKSHOP_FINISHED = True  # every third Workshop shift makes a chair, lantern or toolkit
UPKEEP_HOUR, SALARY_HOUR = 7, 18
DEBT_WARN_DAYS, DEBT_BANK_DAYS = 3, 5  # unpaid upkeep: a public notice, then the Bank takes it
PRICES = {"meal": 3, "drink": 1, "treatment": 4}
SKILL_MAX_LEVEL, SKILL_XP_PER_LEVEL = 3, 4

# --- Body and health -------------------------------------------------------------------------

CARRY_LIMIT, BACKPACK_CAPACITY = 10, 5
LOW_ENERGY = 25  # below this, the villager is warned of a faint
NIGHT_TALK_ENERGY = 20  # below this at night, nobody pulls you into talk
FAINT_REST, BED_REST = 6, 8  # energy an unconscious body regains an hour (Clinic: bed rest)
DAMP_HOUSE = 25  # below this condition a house no longer gives a full night's rest
ZERO_ENERGY_FADE = 48  # hours at 0 energy before death (doc 24; the name is kept for saves)
SICK_LEAVE_HOURS = 12
SICK_LEAVE_PENALTY = {"mood": -5, "health": -5}  # a shift worked while on sick leave

# --- Bank and justice ------------------------------------------------------------------------

BANK_GARNISH = 3  # an overdue borrower gives the Bank a third of each wage
BANK_LOW_STANDING = 30  # the rule lends to nobody the village distrusts
BANK_DEFAULT_GRACE = 72  # hours past due before a loan is defaulted
BANK_BAN_HOURS = 7 * 24
CRIMES = {  # kind: (fine to the Treasury, hours detained, damages to the victim)
    "insulted": (2, 0, 0), "shoved": (5, 0, 0), "punched": (20, 6, 5), "stole": (0, 4, 0),
    "broke_in": (5, 4, 0), "vandalised": (5, 0, 0), "attacked": (20, 10, 5),
    "killed": (100, 48, 0), "broke_curfew": (5, 2, 0),
    "arson": (30, 24, 0), "refused_evacuation": (10, 0, 0), "fraud": (30, 12, 0),  # doc 35
    "blackmailed": (30, 12, 0),  # plan 39
}  # fmt: skip

JURY_TRIALS = True  # serious crimes go before five villagers, not the Warden alone (plan 39)

# --- Disasters (doc 35) --------------------------------------------------------------------

FIRE_CHANCE = 0.10  # a random fire somewhere on the island, a day (doubled in a heatwave)
WEAR_FLOOR = 10  # weather and age never take a place below this; only fire and the like do
OVERGROWTH = True  # neglected places and roads grow over (off for older saves)

# --- The seasons, the Story Director and the new parts of plan 39 ---------------------------

SEASON_DAYS = 8  # days in a season; a year is four. 0: no seasons (older saves)
FIRST_SEASON = "spring"  # the season of day 1
ANIMALS = True  # goats and hens at the Farm, pets, fishing trips (off for older saves)
BUSINESSES = True  # shops have a till and an owner, and can be sold and lost (off for older saves)
NEIGHBOUR = True  # the other island: letters, treaties and tariffs (off for older saves)
# What a shift makes in each season, against the usual: spring, summer, autumn, winter.
SEASON_YIELD = {"farm": [0.8, 1.3, 1.5, 0.3], "port": [1.0, 1.0, 1.0, 0.7],
                "olive_grove": [0.5, 0.5, 2.0, 0.5]}  # fmt: skip
# A log's hours and price, how many work and gathering give, and when the village pile is full.
FIREWOOD = {"burn": 12, "price": 1, "shift": 4, "gather": 4, "pile": 60}
DIRECTOR = "natural"  # how soon it stirs a quiet village: off, calm, natural or dramatic

# --- The calendar ----------------------------------------------------------------------------

CALENDAR = {  # weekday: (name, place, from hour, to hour, what it gives)
    "Wednesday": ("Town meeting", "town_hall", 18, 20,
                  "the governor reports and proposals are read out; social +3 for those there"),
    "Friday": ("Tavern night", "tavern", 19, 22, "drinks half price, songs; social +5"),
    "Saturday": ("Market day", "market", 9, 14, "full stalls and prices 20% lower"),
    "Sunday": ("Remembrance", "graveyard", 11, 12, "a gathering for the dead; mood +5, social +5"),
}  # fmt: skip

# --- How the values are served ---------------------------------------------------------------

# The factory values, taken out of the module namespace so that every ``defaults.NAME`` goes
# through ``__getattr__`` below and returns the open simulation's own value.
FACTORY: dict[str, Any] = {name: globals().pop(name) for name in list(__all__)}
__all__ = [*__all__, "FACTORY", "factory", "set_reader"]

_reader: list[Callable[[str], Any] | None] = [None]


def set_reader(reader: Callable[[str], Any] | None) -> None:
    """The store that knows the open simulation's values (registered by the database layer)."""
    _reader[0] = reader


def factory(name: str) -> Any:
    return copy.deepcopy(FACTORY[name])


def _merge(base: Any, saved: Any) -> Any:
    """A saved dict is laid over the factory dict, so settings added later still have values."""
    if isinstance(base, dict) and isinstance(saved, dict):
        return {**base, **saved}
    return saved


def __getattr__(name: str) -> Any:
    if name not in FACTORY:
        raise AttributeError(f"no default called {name}")
    base = factory(name)
    saved = _reader[0](name) if _reader[0] else None
    return base if saved is None else _merge(base, saved)
