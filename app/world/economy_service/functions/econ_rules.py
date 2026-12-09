"""The economy settings the Overseer can adjust on the Economy page (plan 14: E4, E5, E7, E8).
Stored as JSON in ``world_state``; unknown keys are ignored."""

from __future__ import annotations

import json

from app import defaults
from app.foundation.database_service.errors import DatabaseNotConfigured
from app.foundation.database_service.repositories import world_state

__all__ = ["DEFAULTS", "get", "set_rules"]

DEFAULTS = defaults.ECON_RULES
_LIMITS = {
    "wage": (0, 100), "meal": (0, 100), "upkeep": (0, 100), "salary": (0, 500),
    "mayor_salary": (0, 500), "councillor_salary": (0, 500), "bank_capital": (0, 100000),
    "loan_interest": (0, 100), "max_loan": (1, 100000), "lend_share": (0.0, 1.0),
    "savings_rate": (0, 20), "import_duty": (0, 100), "export_duty": (0, 100),
    "stall_fee": (0, 20), "boat_buys": (0, 100), "banker_wage": (0, 500),
    "paper_price": (0, 20), "gig_fee": (0, 100),
}  # fmt: skip


def get() -> dict:
    try:
        saved = json.loads(world_state.get("econ_rules") or "{}")
    except DatabaseNotConfigured:
        saved = {}
    return {**DEFAULTS, **{k: v for k, v in saved.items() if k in DEFAULTS}}


def set_rules(**changes: object) -> dict:
    found = get()
    for key, value in changes.items():
        if key not in DEFAULTS or value is None:
            continue
        if key == "public_jobs":
            found[key] = [str(v) for v in value]  # type: ignore[union-attr]
            continue
        low, high = _LIMITS[key]
        number = float(value) if isinstance(low, float) else int(value)  # type: ignore[arg-type]
        found[key] = max(low, min(high, number))
    world_state.set_value("econ_rules", json.dumps(found))
    return found
