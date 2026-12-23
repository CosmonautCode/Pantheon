"""Where an ambition comes from: the villager's profile, or their own choice in the night's diary.

The diary is written each night anyway, so choosing costs no model call of its own: when a villager
has no ambition (or may give up one that goes nowhere), the diary request asks for one more line in
a fixed form, which is taken out of the entry again.
"""

from __future__ import annotations

import logging
import re

from app.foundation.common_service import agents
from app.foundation.database_service.repositories import ambitions, bodies
from app.sim.ambition_service.functions import kinds

__all__ = ["CHANGE_AFTER", "GOAL_HOURS", "REST", "ask", "seed", "settle", "take"]

logger = logging.getLogger(__name__)
REST = 48  # hours after an ambition ends before the next
CHANGE_AFTER = 72  # hours before one that goes nowhere may be given up
STUCK = 50  # below this progress it goes nowhere
GOAL_HOURS = 120  # a small goal is dropped after this
_FORM = "kind | who or what (or none) | number (or 0) | why, in a few words"
_LINE = re.compile(
    r"^\W*(AMBITION|GOAL)\W*:\W*(\w+)\s*\|([^|\n]*)\|([^|\n]*)\|\s*(.+?)\s*$",
    re.IGNORECASE | re.MULTILINE,
)


def _add(slug: str, rank: int, want: kinds.Want, round_no: int) -> None:
    found = ambitions.add(slug, rank, want.kind, want.target, want.amount, want.why, round_no)
    ambitions.set_progress(found, kinds.progress(slug, want))


def seed(slug: str, round_no: int) -> bool:
    """The ambition from the villager's profile, once. False: they must choose for themselves."""
    raw = agents.profile(slug).ambition
    if not raw or ambitions.of(slug):
        return False
    try:
        want = kinds.clean(slug, raw["kind"], raw.get("target", ""), int(raw.get("amount") or 0),
                           raw.get("why", ""))  # fmt: skip
    except (KeyError, ValueError) as err:  # someone left out, or a place this map has or lacks
        logger.info("The ambition of %s does not fit this world: %s", slug, err)
        return False
    _add(slug, 0, want, round_no)
    return True


def _needs(slug: str, round_no: int) -> tuple[bool, bool, bool]:
    """(must choose an ambition, may change it, may set a small goal)."""
    every = ambitions.of(slug)
    life = next((a for a in every if a["rank"] == 0), None)
    if life is None:
        return True, False, False
    if life["status"] != "open":
        return round_no - (life["ended_round"] or 0) >= REST, False, False
    stuck = life["progress"] < STUCK and round_no - life["since_round"] >= CHANGE_AFTER
    goal = any(a["rank"] == 1 and a["status"] == "open" for a in every)
    return False, stuck, not goal


def ask(slug: str, round_no: int) -> str:
    """What tonight's diary request adds, or an empty text."""
    must, change, goal = _needs(slug, round_no)
    if not (must or change or goal):
        return ""
    form = "The kinds: " + "; ".join(f"{k}: {v[2]}" for k, v in kinds.KINDS.items()) + "."
    if must:
        return ("\nThen decide what you want most from life, something that fits who you are, and "
                f"add one last line in exactly this form:\nAMBITION: {_FORM}\n{form}")  # fmt: skip
    parts = []
    if change:
        parts.append(f"if you have truly given up what you wanted most, AMBITION: {_FORM}")
    if goal:
        parts.append(f"if there is one small thing you want to manage this week, GOAL: {_FORM}")
    return f"\nYou may add one last line: {', or '.join(parts)}\n{form}"


def take(slug: str, text: str, round_no: int) -> str:
    """Read the choice out of a diary entry. Returns the entry without that line."""
    must, change, goal = _needs(slug, round_no)
    for word, kind, target, amount, why in _LINE.findall(text):
        life = word.upper() == "AMBITION"
        if not ((must or change) if life else goal):
            continue
        target = "" if target.strip().lower() in ("none", "-") else target
        number = int(re.sub(r"\D", "", amount)[:6] or 0)
        try:
            want = kinds.clean(slug, kind, target, number, why)
        except ValueError as err:
            logger.info("%s chose something that does not fit: %s", slug, err)
            continue
        for old in ambitions.open_(slug) if life else []:
            if old["rank"] == 0:
                ambitions.end(old["id"], "changed", round_no)
        _add(slug, 0 if life else 1, want, round_no)
        break
    return _LINE.sub("", text).strip()


def settle(slug: str, round_no: int) -> None:
    """After the diary: a small goal that took too long is dropped, and someone who had to choose
    and did not gets something that suits their best skill."""
    for old in ambitions.open_(slug):
        if old["rank"] == 1 and round_no - old["since_round"] >= GOAL_HOURS:
            ambitions.end(old["id"], "changed", round_no)
    if not _needs(slug, round_no)[0]:
        return
    skills = {k: v for k, v in bodies.get(slug).skills.items() if "_" not in k}  # not practice
    tries = [("mastery", name, 3, "it is what I am good at")
             for name in sorted(skills, key=skills.get, reverse=True)]  # fmt: skip
    tries += [("wealth", "", n, "I want to stand on my own feet") for n in (400, 1000, 5000)]
    for kind, target, amount, why in tries:
        try:
            _add(slug, 0, kinds.clean(slug, kind, target, amount, why), round_no)
            return
        except ValueError:
            continue
