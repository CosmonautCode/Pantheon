"""Fixed trust and feeling effects of deeds (doc 05 table)."""

from __future__ import annotations

from app.foundation.common_service import agents
from app.mind.relationship_service.functions import score

__all__ = ["DEEDS", "apply_deed"]

DEEDS: dict[str, tuple[int, int]] = {
    "promise_kept": (4, 2),
    "loan_repaid": (4, 2),
    "promise_broken": (-8, -4),
    "loan_defaulted": (-8, -4),
    "gift": (1, 4),
    "helped": (5, 6),
    "taught": (5, 6),
    "treated": (5, 6),
    "carried": (5, 6),
    "fair_trade": (2, 1),
    "stolen_from": (-25, -15),
    "shoved": (-10, -10),
    "punched": (-20, -20),
    "insulted": (-4, -8),
    "friend_harmed": (-8, -10),
    "apology_accepted": (5, 5),
    "false_claim": (-6, -3),
    "thanked": (2, 3),
    "complaint_upheld": (-5, -8),
    "hugged": (1, 4),
    "treated_to_food": (2, 4),
}


def apply_deed(
    observer: str, other: str, deed: str, *, round_no: int, reason: str, strength: float = 1.0
) -> None:
    """``observer`` learns that ``other`` did ``deed``. Half strength when only told."""
    if observer == other or deed not in DEEDS:
        return
    trust, feeling = DEEDS[deed]
    with agents.use(observer):
        score.apply(
            other, round(trust * strength), round(feeling * strength), kind=deed, reason=reason,
            round_no=round_no,
        )  # fmt: skip
