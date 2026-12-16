"""The settings catalogue for the New simulation screen: every setting with its group, label,
help, factory value, current value and kind (number, switch, text, list or table)."""

from __future__ import annotations

from typing import Any

from app import defaults
from app.foundation.database_service.repositories import sim_settings
from app.foundation.sim_settings_service.functions import descriptions

__all__ = ["GROUPS", "catalogue", "kind_of", "validate"]

GROUPS = ("Pace", "Starting state", "Economy", "Work and pay", "Government", "Health and sleep",
          "Bank and justice", "Disasters", "Village life")  # fmt: skip


def kind_of(value: Any) -> str:
    if isinstance(value, bool):
        return "switch"
    if isinstance(value, int | float):
        return "number"
    if isinstance(value, str):
        return "text"
    if isinstance(value, dict) and all(
        isinstance(v, int | float | bool | str) for v in value.values()
    ):
        return "fields"  # a small form: one field per key
    return "table"  # lists and nested values: edited as JSON


def catalogue(factory_only: bool = False) -> list[dict[str, Any]]:
    """Every setting. ``factory_only`` for a new simulation: the factory values, not the open
    simulation's."""
    saved = {} if factory_only else sim_settings.all_values()
    found = []
    for name, (group, label, about, live) in descriptions.CATALOGUE.items():
        base = defaults.factory(name)
        found.append({"key": name, "group": group, "label": label, "help": about, "live": live,
                      "kind": kind_of(base), "factory": base,
                      "choices": list(descriptions.CHOICES.get(name, ())),
                      "value": base if factory_only else getattr(defaults, name),
                      "changed": name in saved})  # fmt: skip
    return sorted(found, key=lambda s: GROUPS.index(s["group"]))


def _within(value: Any, limits: tuple[int, int]) -> bool:
    return limits[0] <= value <= limits[1]


def validate(values: dict[str, Any]) -> dict[str, Any]:
    """Keep known settings whose value has the factory value's shape; refuse the rest."""
    clean, problems = {}, []
    for name, value in values.items():
        if name not in defaults.FACTORY:
            problems.append(f"{name}: unknown")
            continue
        base = defaults.factory(name)
        number = isinstance(base, int | float) and not isinstance(base, bool)
        if number and (isinstance(value, bool) or not isinstance(value, int | float)):
            problems.append(f"{name}: needs a number")
        elif isinstance(base, bool) and not isinstance(value, bool):
            problems.append(f"{name}: needs on or off")
        elif isinstance(base, dict | list | tuple | str) and not isinstance(
            value, type(base) | list
        ):
            problems.append(f"{name}: needs a {type(base).__name__}")
        elif name in descriptions.LIMITS and not _within(value, descriptions.LIMITS[name]):
            low, high = descriptions.LIMITS[name]
            problems.append(f"{name}: from {low} to {high}")
        elif name in descriptions.CHOICES and value not in descriptions.CHOICES[name]:
            problems.append(f"{name}: one of {', '.join(descriptions.CHOICES[name])}")
        else:
            clean[name] = (
                int(value) if isinstance(base, int) and not isinstance(base, bool) else value
            )
    if problems:
        raise ValueError("; ".join(problems))
    return clean
