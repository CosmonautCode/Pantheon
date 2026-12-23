"""How a nation stands with us: regard from -100 to 100 in seven levels (the user's choice of
2026-12-23), and what Altis's help costs and how long it takes at each level."""

from __future__ import annotations

__all__ = ["AID", "LEVELS", "level_of"]

# Each level and the lowest regard in it: three below Neutral, three above.
LEVELS: tuple[tuple[str, int], ...] = (
    ("Hostile", -100), ("Dismissive", -75), ("Wary", -50), ("Neutral", -25),
    ("Cooperative", 25), ("Friendly", 50), ("Allied", 75),
)  # fmt: skip
# Altis's help at each level: (share of the usual price, hours until it lands). Never refused.
AID: dict[str, tuple[float, int]] = {
    "Allied": (0.3, 1), "Friendly": (0.85, 2), "Cooperative": (1.0, 2), "Neutral": (1.0, 2),
    "Wary": (1.3, 4), "Dismissive": (1.5, 6), "Hostile": (2.0, 8),
}  # fmt: skip


def level_of(regard: int) -> str:
    return next(name for name, low in reversed(LEVELS) if regard >= low)
