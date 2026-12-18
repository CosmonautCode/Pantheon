"""Hourly aggregates for food and money flowing through the village. Food is made here
(``food_produced``), brought by the boat to the Market (``food_brought``), bought in from the
boat or as relief bread (``food_bought``), and eaten (``food_consumed``)."""

from __future__ import annotations

from app.foundation.database_service.functions import world_db

__all__ = ["add", "balance", "for_round"]

_FIELDS = (
    "food_produced", "food_consumed", "money_spent", "money_earned", "food_brought", "food_bought",
)  # fmt: skip


def add(
    round_no: int,
    *,
    food_produced: int = 0,
    food_consumed: int = 0,
    money_spent: int = 0,
    money_earned: int = 0,
    food_brought: int = 0,
    food_bought: int = 0,
) -> None:
    if round_no <= 0:
        return
    amounts = (food_produced, food_consumed, money_spent, money_earned, food_brought, food_bought)
    if any(not isinstance(value, int) or value < 0 for value in amounts):
        raise ValueError("metric flow amounts must be non-negative integers")
    if not any(amounts):
        return
    with world_db.write() as conn:
        conn.execute(
            "INSERT INTO metric_flows "
            f"(round, {', '.join(_FIELDS)}) VALUES (?, ?, ?, ?, ?, ?, ?) "
            "ON CONFLICT(round) DO UPDATE SET "
            "food_produced = food_produced + excluded.food_produced, "
            "food_consumed = food_consumed + excluded.food_consumed, "
            "money_spent = money_spent + excluded.money_spent, "
            "money_earned = money_earned + excluded.money_earned, "
            "food_brought = food_brought + excluded.food_brought, "
            "food_bought = food_bought + excluded.food_bought",
            (round_no, *amounts),
        )


def for_round(round_no: int) -> dict[str, int]:
    with world_db.connect() as conn:
        row = conn.execute(
            f"SELECT {', '.join(_FIELDS)} FROM metric_flows WHERE round = ?",
            (round_no,),
        ).fetchone()
    return {field: int(row[field]) for field in _FIELDS} if row else dict.fromkeys(_FIELDS, 0)


def balance() -> int:
    """Food in (made, brought, bought) minus food eaten, over the whole world so far."""
    with world_db.connect() as conn:
        row = conn.execute(
            "SELECT COALESCE(SUM(food_produced + food_brought + food_bought - food_consumed), 0) "
            "AS remaining FROM metric_flows"
        ).fetchone()
    return int(row["remaining"])
