"""The campaign while an election is open (plan 39, feature 6): the candidates debate, and the paper
guesses the result."""

from __future__ import annotations

from collections import Counter

from app.foundation.common_service import agents, village_time
from app.foundation.database_service.repositories import bodies, relationships
from app.world.gathering_service import get_gathering_manager
from app.world.governance_service.functions import elections

__all__ = ["on_round", "poll"]


def _leaning(slug: str, candidates: list[str]) -> str:
    with agents.use(slug):
        feels = {c: (relationships.get(c) or {}).get("feeling") or 0 for c in candidates}
    return max(sorted(feels), key=feels.get)


def poll(round_no: int) -> str:
    """The paper's guess before the vote closes: the votes cast, and how the others lean."""
    found = elections.current()
    if not found or len(found["candidates"]) < 2 or round_no >= found["closes"]:
        return ""
    lean = Counter(found["votes"].get(b.slug) or _leaning(b.slug, found["candidates"])
                   for b in bodies.living())  # fmt: skip
    shares = ", ".join(f"{agents.name_of(s)} {round(100 * n / lean.total())}%"
                       for s, n in lean.most_common())  # fmt: skip
    return f"ELECTION POLL: {shares}. Voting closes {village_time.label(found['closes'])}."


def on_round(round_no: int) -> None:
    """With two candidates or more, they debate that afternoon."""
    found = elections.current()
    if not found or len(found["candidates"]) < 2 or found.get("debate"):
        return
    pair = [c for c in found["candidates"] if not bodies.get(c).is_dead][:3]
    if len(pair) > 1 and get_gathering_manager().book(
        "debate", round_no, about=pair, hosts=pair, leader=pair[0]
    ):
        found["debate"] = True
        elections.save(found)
