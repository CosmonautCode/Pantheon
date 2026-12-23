"""One shift of work (doc 34). The ``work`` tool plays one; a work block (``blocks.py``) plays one
each hour with no model turn. A shift is allowed at your own place, at your public role's
place, as staff or hired at a place (your goods go to its keeper), or on public works.
"""

from __future__ import annotations

from app import defaults
from app.foundation.common_service import seeded, village_time
from app.foundation.common_service.models.tools import Refused
from app.foundation.database_service.repositories import bodies, events, metric_flows, world_state
from app.foundation.database_service.repositories import jobs as register
from app.world.economy_service import get_economy_manager
from app.world.item_service import get_item_manager
from app.world.map_service import get_map_manager
from app.world.needs_service import get_needs_manager
from app.world.work_service.functions import employment

__all__ = ["JOBS", "check", "play", "shifts_today"]

JOBS = {  # place: (what the work is, goods made). Who works where is the job register (plan 37).
    "farm": ("work the fields", "apple"),
    "workshop": ("work at the bench", "parts"),
    "cafe": ("help in the kitchen", "bread"),
    "clinic": ("help the doctor", None),
    "press": ("set type for the paper", None),
    "watch_house": ("patrol the village", None),
    "library": ("catalogue the archive", None),
    "market": ("run a stall", None),
    "park": ("busk and perform", None),
    "town_hall": ("do clerk work", None),
    "tavern": ("pull pints", None),
    "bank": ("count the vault", None),
    "graveyard": ("dig and tend graves", "flowers"),
    "black_market": ("run odd jobs", None),
    "port": ("haul the nets", "fish"),
    "olive_grove": ("tend the olives and work the press", "olive_oil"),
}
_NAMES = {"apple": ("apple", "apples"), "vegetables": ("vegetable", "vegetables"),
          "flour": ("bag of flour", "bags of flour")}  # fmt: skip


def shifts_today(slug: str, round_no: int) -> int:
    day = village_time.day_of(round_no)
    return sum(1 for e in events.latest(800, kind="worked")
               if e["actor"] == slug and village_time.day_of(e["round"]) == day)  # fmt: skip


def check(slug: str, place: str, round_no: int) -> dict:
    """Who pays and who keeps the goods for a shift here. Raises ``Refused`` when not allowed."""
    me = bodies.get(slug)
    if me is None or place not in JOBS:
        raise Refused("There is no work here.")
    owner = register.keeper_of(place)
    if place == "clinic" and me.skill("medicine") < 1:
        raise Refused("Only someone with Medicine skill can work at the Clinic.")
    if me.energy < defaults.TIRED_ENERGY:
        raise Refused("You are too tired to work. Eat, rest or go home and sleep.")
    if village_time.hour_of(round_no) == defaults.LUNCH_HOUR:
        raise Refused("It is the lunch break (12:00 to 13:00). Eat and rest; work resumes then.")
    if shifts_today(slug, round_no) >= defaults.MAX_SHIFTS:
        raise Refused(f"You have worked {defaults.MAX_SHIFTS} shifts today. Rest, eat, see people.")
    economy = get_economy_manager()
    own = owner == slug
    job = register.job_of(slug) or {}
    staff = job.get("place") == place and job.get("post") == register.STAFF
    role = job.get("place") == place and int(job.get("salary") or 0) > 0
    works = economy.public_works_post(slug) == place
    in_public = place in economy.rules()["public_jobs"]
    hired = None if own or role or works else employment.contract(slug, place)
    if staff and not hired and owner and not in_public:  # staff are paid by the keeper
        hired = {"owner": owner, "worker": slug, "place": place, "wage": job.get("wage", 0)}
    if staff and not (owner or in_public or role):
        raise Refused("Nobody keeps this place now, so nobody pays for work here. Take it over "
                      "(take_over) or find other work.")  # fmt: skip
    if not (own or role or works or hired or staff):
        raise Refused("Nobody has hired you here. Ask the keeper to hire you, take over a "
                      "vacant place (take_over), or work at your own place.")  # fmt: skip
    public = ((own or staff) and in_public) or role or works
    keeper = slug if own else (hired["owner"] if hired else None)
    return {"own": own, "public": public, "hired": hired, "works": works, "keeper": keeper}


def _output(slug: str, place: str, goods: str) -> int:
    """How many a shift makes (doc 35). A finished good is always one. Level 2 in the trade's
    skill makes one more, level 3 two more (doc 36). Public works make the same."""
    if goods in employment.FINISHED:
        return 1
    me = bodies.get(slug)
    if place == "farm":
        return defaults.FARM_OUTPUT_PER_SHIFT + (max(0, me.skill("farming") - 1) if me else 0)
    made = int(defaults.SHIFT_OUTPUT.get(place, 1))
    if place == "workshop" and made > 1 and me:
        made += max(0, me.skill("crafting") - 1)
    return made


def _goods(slug: str, place: str, keeper: str | None, works: bool, round_no: int) -> str:
    """Make what the shift makes: for the owner (or its employer), or for the Market stall on
    public works. Returns a note for the worker."""
    if place == "tavern" and keeper:
        poured = get_item_manager().refill_bar()
        return f" You put {poured} drinks behind the bar." if poured else " The bar is full."
    count = shifts_today(slug, round_no)
    day = village_time.day_of(round_no)
    goods = employment.goods_for(place, count, day) if keeper or works else None
    if not goods:
        return ""
    maps = get_map_manager()
    if maps.is_winter(round_no) and (works or place == "farm"):  # plan 39: fields sleep
        logs = int(defaults.FIREWOOD["shift"])
        note = get_item_manager().cut_wood(slug, logs, round_no, paid=not works)
        if works:
            return note
    else:
        note = ""
    share = _output(slug, place, goods) * maps.season_yield(place, round_no)
    part = seeded.chance(world_state.get_int("seed", 7), round_no, share % 1, "crop", slug)
    quantity = int(share) + part
    if not quantity:
        return note or " Nothing was ready to bring in this time."
    if works:
        get_economy_manager().public_works_harvest(goods, quantity)
        produced, where = quantity, " It goes to the Market stall."
    else:
        try:
            made = get_item_manager().quality_for(slug) if goods in employment.FINISHED else "plain"
            produced = get_item_manager().grant(keeper, goods, quantity, made)
        except Refused:
            return " Hands are full, so nothing more could be made."
        where = "" if keeper == slug else " It goes to your employer."
    if get_item_manager().is_food(goods):
        metric_flows.add(round_no, food_produced=produced)
    single, many = _NAMES.get(goods, (goods.replace("_", " "),) * 2)
    made = f"{produced} {single if produced == 1 else many}"
    sell = " Sell it at the Market, to a shop, to a buy order or to the boat." if not where else ""
    return f" You made {made}.{where}{sell}{note}"


def play(slug: str, place: str, round_no: int) -> tuple[int, dict]:
    """One shift. Returns the ``worked`` event id and what ``check`` found, with a ``note``."""
    found = check(slug, place, round_no)
    me = bodies.get(slug)
    unwell = slug in get_needs_manager().on_sick_leave(round_no)
    if unwell:
        bodies.add_stats(slug, mood=-5, health=-5)
    pay = 0
    if place == "park" and found["own"]:  # busking: those listening tip a euro if they can
        for body in bodies.at_place("park"):
            if body.slug != slug and body.credits > 0:
                pay += get_economy_manager().sale(body.slug, slug, 1, "A tip")
    bodies.add_stats(slug, energy=-defaults.SHIFT_ENERGY)
    note = _goods(slug, place, found["keeper"], found["works"], round_no)
    if unwell:
        note += " You should be resting: it costs you mood and health."
    employer = found["hired"]["owner"] if found["hired"] else None
    event_id = events.append(round_no, "worked", actor=slug, place=place,
                             text=f"{me.first_name} went to {JOBS[place][0]}.",
                             data={"pay": pay, "employer": employer})  # fmt: skip
    return event_id, {**found, "pay": pay, "note": note}
