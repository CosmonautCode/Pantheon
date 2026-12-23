"""The Altis Federation on day 1: seven islands and about 1.8 million people, led by a
Chancellor. Its helicopters, soldiers and supply boat are the help we call. We are not part of it.
"""

from __future__ import annotations

from random import Random
from typing import Any

__all__ = ["HOME", "first"]

HOME = 30  # the regard it starts at and drifts back to
_CHANCELLORS = ("Iras Vell", "Maren Doukas", "Teodor Hale", "Livia Sarn", "Alekos Brand")


def first(rng: Random) -> dict[str, Any]:
    return {"id": "altis", "name": "Altis", "full": "Altis Federation",
            "governor": {"name": rng.choice(_CHANCELLORS), "title": "Chancellor"},
            "islands": 7, "people": 1_800_000, "regard": HOME, "signed": [], "events": {},
            "war": None, "letter": None, "last_letter": 0, "next_letter": 0, "arms": 0,
            "flights": 0, "paid": 0, "history": []}  # fmt: skip
