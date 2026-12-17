"""A zombie is here (doc 35, the user's rule of 2026-12-17): nobody carries on as if nothing
happened. When a zombie is at a place, everyone there is told at once, sleepers wake, and each of
them gets a reaction turn before it attacks (``scheduler.py``). While it stays:

- the first line of what they read is the danger and the ways out of it,
- work, shopping, cooking and the like are not offered (``MUNDANE``),
- someone with a gun may shoot it (``shoot_zombie``).
"""

from __future__ import annotations

from pydantic_ai import RunContext

from app.foundation.common_service import agents
from app.foundation.common_service.models.tools import ANY_TURN, Refused, ToolDef, TurnRun
from app.foundation.database_service.repositories import bodies, custom_items, events, items
from app.world.disaster_service.functions import outbreak

__all__ = ["MUNDANE", "TOOLS", "alarm", "banned", "danger", "gun_of", "shoot_zombie"]

MUNDANE = frozenset(
    "work start_shift craft cook harvest fish pick_flowers watch_the_sea give_golf_lesson buy_item "
    "buy_meal buy_drink order_a_round sell_item sell_to_boat sell_to_order buy_from_boat "
    "buy_wholesale buy_contraband fence_item list_contraband list_for_sale unlist browse_jobs "
    "check_prices check_projects contribute start_project post_notice post_buy_order post_job "
    "post_offer post_want post_public_job set_price set_restock stock_shelf study_skill teach "
    "write_article write_diary read_diary read_newspaper read_constitution read_letters "
    "read_notice_board read_public_record read_rulings send_letter submit_proposal list_proposals "
    "vote comment_on_proposal propose_event propose_marriage rest meditate self_care sleep "
    "sit_on_bench pray look_beyond visit_grave walk_with help_with_work repair_place inspect_place "
    "clear_weeds build_here deliver_materials insure radio_order radio_contact deposit withdraw "
    "apply_for_loan file_complaint form_group bury store_item take_item start_conversation".split()
)

def gun_of(slug: str) -> str | None:
    """The gun they carry: an item whose use on someone kills."""
    for held in items.held(slug):
        found = custom_items.get(held["kind"])
        if found and found["target_effects"].get("health", 0) <= -100:
            return held["kind"]
    return None


def alarm(round_no: int) -> dict[str, str]:
    """Tell everyone who shares a place with a zombie. Returns ``{villager: what they see}`` for
    those who can react."""
    turned, found = outbreak.zombies(), {}
    for place in {b.place for s in turned if (b := bodies.get(s))}:
        here = bodies.at_place(place)
        living = [b for b in here if b.slug not in turned and not b.is_dead]
        if not living:
            continue
        names = ", ".join(b.name for b in here if b.slug in turned)
        text = (f"A ZOMBIE IS HERE! {names} has turned: feral, infected, lunging at whoever is "
                "closest. One bite and you become one within the hour.")  # fmt: skip
        events.append(round_no, "zombie_here", actor=next(b.slug for b in here if b.slug in turned),
                      place=place, text=text)  # fmt: skip
        for body in living:
            if body.status == "asleep":
                bodies.update(body.slug, status="awake", status_until=None)
            if body.status in ("awake", "asleep"):
                found[body.slug] = text
    return found


def danger(slug: str) -> str | None:
    """The line that comes before everything else while a zombie is at their place."""
    body = bodies.get(slug)
    here = outbreak.zombies_at(body.place) if body else []
    if not here or slug in here:
        return None
    names = ", ".join(agents.name_of(s) for s in here)
    ways = ["go_to another place, now"]
    if body.place != body.home_place:
        ways.insert(0, "flee (run home), then board_up_home so it cannot get in")
    ways.append("shoot_zombie" if gun_of(slug) else "punch it only if you cannot get away (30% "
                "chance of a bite each time, 3 hits to put it down)")  # fmt: skip
    return (f"DANGER: {names} is a zombie and is HERE with you. It attacks this hour, and a bite "
            f"is death. Your life comes first; drop everything else. Ways out: {'; '.join(ways)}. "
            "Shout a warning if you can, but do not stay to talk or work.")  # fmt: skip


def banned(slug: str) -> set[str]:
    return set(MUNDANE) if danger(slug) else set()


async def shoot_zombie(ctx: RunContext[TurnRun], villager: str = "") -> str:
    """Shoot a zombie that is here with the gun you carry. It takes 3 shots to put one down. There
    is no risk of a bite, but the noise draws others.

    Args:
        villager: Which zombie (optional when there is only one).
    """
    run = ctx.deps
    here, gun = outbreak.zombies_at(run.place), gun_of(run.slug)
    target = agents.slug_for(villager) if villager.strip() else (here[0] if here else None)
    if gun is None:
        raise Refused("You have no gun.")
    if target not in here:
        raise Refused("That is not a zombie here.")
    down = outbreak.shoot(target, run.slug, run.round)
    name = agents.name_of(target).split()[0]
    return f"You fire the {gun}. " + (f"{name} goes down for good." if down else
                                      f"{name} staggers but keeps coming.")  # fmt: skip


TOOLS = (
    ToolDef(shoot_zombie, tier="situational", needs=frozenset({"can_shoot_zombie"}), minutes=1,
            kinds=ANY_TURN),
)  # fmt: skip
