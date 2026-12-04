"""Repeatable random draws: the world seed, the round and a salt make the same numbers again.

A leaf module. Every random choice in the world goes through ``rng`` so a run can be replayed.
"""

from __future__ import annotations

import random

__all__ = ["chance", "rng"]


def rng(seed: int, round_no: int, *salt: object) -> random.Random:
    return random.Random(f"{seed}:{round_no}:" + ":".join(str(s) for s in salt))


def chance(seed: int, round_no: int, probability: float, *salt: object) -> bool:
    return rng(seed, round_no, *salt).random() < probability
