"""The four government presets of the New simulation page (doc 34 section 5). A preset is a set
of simulation settings; the page fills its rows from it and the user may change any of them.
The money numbers are the economy model's (doc 34 step 4a)."""

from __future__ import annotations

from typing import Any

from app import defaults
from app.world.governance_service.functions import law_forms

__all__ = ["ACTIONS", "PRESETS", "catalogue"]

# Actions a ban may name (the tool names), and the actions a law in words may charge.
ACTIONS = ("post_notice", "write_article", "form_group", "sign_petition", "insult", "punch",
           "shove", "steal", "vandalise", "break_in", "buy_wholesale", "sell_to_boat",
           "buy_from_boat", "hire", "submit_proposal", "fight", "attack")  # fmt: skip


def _law(kind: str, text: str = "", **details: Any) -> dict[str, Any]:
    return {"kind": kind, "text": text, "details": details}


_CRIME_LAWS = [_law("law", "Fighting is a crime.", tool="fight"),
               _law("law", "Stealing is a crime.", tool="steal"),
               _law("law", "Vandalism is a crime.", tool="vandalise")]  # fmt: skip

PRESETS: dict[str, dict[str, Any]] = {
    "default": {
        "label": "Default",
        "about": "As now: no leader until one is elected, no laws.",
        "values": {},
    },
    "dictatorship": {
        "label": "Dictatorship",
        "about": "Cyrus rules by decree. No votes, a curfew, no free speech, harsh punishment.",
        "values": {
            "STARTING_OFFICES": {"mayor": "cyrus", "treasurer": "waffles", "constable": "rex"},
            "STARTING_REGIME": "dictatorship",
            "NATION": {"tax_rate": 15},
            "ECON_RULES": {"mayor_salary": 5},
            "STARTING_LAWS": [
                _law("votes_suspended"),
                _law("curfew", **{"from": 21, "to": 6}),
                *[
                    _law("ban", tool=t, villager=law_forms.EVERYONE)
                    for t in (
                        "post_notice",
                        "write_article",
                        "form_group",
                        "sign_petition",
                        "insult",
                    )
                ],
                *_CRIME_LAWS,
                _law("punishment", fines=3, detention=4),
                _law("close_place", place="black_market"),
                "The ruler's word is law. Gatherings of more than three need the ruler's leave.",
            ],  # fmt: skip
        },
    },
    "democracy": {
        "label": "Democracy",
        "about": "Cyrus governs with two councillors. Free speech, a 7-day term, no decrees.",
        "values": {
            "STARTING_OFFICES": {"mayor": "cyrus", "treasurer": "waffles"},
            "STARTING_COUNCIL": ["odette", "mira"],
            "NATION": {"tax_rate": 12},
            "ECON_RULES": {"mayor_salary": 8, "councillor_salary": 3},
            "VOTE_RULES": {
                "term_days": 7,
                "decrees_allowed": False,
                "mandatory": True,
                "absence_fine": 2,
            },  # fmt: skip
            "STARTING_LAWS": [
                *_CRIME_LAWS,
                "Every villager may speak, write and gather freely.",
                "The governor answers to the council and to the vote.",
            ],
        },
    },
    "communism": {
        "label": "Communism",
        "about": "Cyrus chairs the state. A basic income, state jobs, price caps, no rich.",
        "values": {
            "STARTING_OFFICES": {"mayor": "cyrus", "treasurer": "waffles", "constable": "rex"},
            "STARTING_REGIME": "emergency rule",
            "NATION": {"tax_rate": 40},
            "STARTING_LAWS": [
                _law("basic_income", amount=2),
                _law("state_jobs"),
                _law("price_cap", item="meal", amount=3),
                _law("price_cap", item="bread", amount=2),
                _law("price_cap", item="fish", amount=3),
                _law("wealth_tax", threshold=40, percent=10),
                _law("close_place", place="black_market"),
                _law("ban", tool="buy_wholesale", villager=law_forms.EVERYONE),
                "From each according to their ability, to each according to their needs.",
            ],
        },
    },
}


_REGIME_WORDS = {"democracy": "Democracy", "emergency rule": "No elections",
                 "dictatorship": "Rule by decree"}  # fmt: skip


def _facts(values: dict[str, Any]) -> list[str]:
    """Three short facts for a preset's box (doc 35): the regime, the tax and who leads."""
    regime = values.get("STARTING_REGIME", "democracy")
    tax = values.get("NATION", {}).get("tax_rate", defaults.factory("NATION")["tax_rate"])
    mayor = values.get("STARTING_OFFICES", {}).get("mayor")
    leader = f"{mayor.capitalize()} leads" if mayor else "No leader until one is elected"
    return [_REGIME_WORDS.get(regime, regime), f"Tax {tax}%", leader]


def catalogue() -> dict[str, Any]:
    """For the New simulation page: the presets (each with its tone and facts for its box), the
    law kinds and the actions."""
    found = {key: {**p, "tone": key, "facts": _facts(p["values"])} for key, p in PRESETS.items()}
    return {"presets": found, "law_kinds": law_forms.KINDS, "actions": list(ACTIONS)}
