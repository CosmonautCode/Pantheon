"""The runs of doc 34 step 4a: the baseline, each option alone, the chosen set and the presets.

Each run plays several seeds. A run passes only when every seed passes.
"""

from __future__ import annotations

from dataclasses import replace

from . import report, world
from .rules import OPTIONS, Rules, base_rules, with_options

__all__ = ["SEEDS", "chosen", "preset", "scenarios", "table"]

SEEDS = (1, 2, 3, 4, 5)
CHOSEN = OPTIONS  # every option the user chose to build (O2 and O12 are not options here)


def chosen(**changes) -> Rules:
    rules = replace(with_options(base_rules(), CHOSEN), bank_backed=True)
    return replace(rules, name="chosen set", **changes)


def preset(name: str) -> Rules:
    """The four government presets of doc 34 section 5, on top of the chosen set, with the
    money numbers this model set (bans, curfews and punishments move no money)."""
    rules = chosen()
    if name == "dictatorship":  # the plan's 25% tax and a €10 ruler starved the banker
        return replace(rules, name="dictatorship", governor="cyrus", tax_rate=15,
                       governor_salary=5)  # fmt: skip
    if name == "democracy":  # a €10 governor and €5 councillors emptied the Treasury
        return replace(rules, name="democracy", governor="cyrus", council=("odette", "mira"),
                       tax_rate=12, governor_salary=8, council_salary=3)  # fmt: skip
    if name == "communism":  # a €5 basic income at 30% tax emptied the Treasury
        return replace(rules, name="communism", governor="cyrus", tax_rate=40, basic_income=2,
                       state_jobs=True, meal_cap=3, wealth_tax=(40, 10))  # fmt: skip
    return replace(rules, name="default preset")


def scenarios() -> list[Rules]:
    found = [base_rules()]
    found += [with_options(base_rules(), [option]) for option in OPTIONS]
    found += [chosen()]
    found += [preset(p) for p in ("default", "dictatorship", "democracy", "communism")]
    return found


def _worst(rows: list[dict]) -> dict:
    """The worst seed's figures: most deaths, highest Gini, lowest Treasury."""
    return {
        **rows[0],
        "deaths": max(r["deaths"] for r in rows),
        "gini": max(r["gini"] for r in rows),
        "treasury": min(r["treasury"] for r in rows),
        "poor_run": max(r["poor_run"] for r in rows),
        "fullness": min(r["fullness"] for r in rows),
        "pass": all(r["pass"] for r in rows),
    }


def table(runs: list[Rules] | None = None, seeds=SEEDS) -> list[dict]:
    rows = []
    for rules in runs or scenarios():
        played = [report.summary(world.run(replace(rules, seed=s))) for s in seeds]
        rows.append(_worst(played))
    return rows


def markdown(rows: list[dict]) -> str:
    head = ("| Run | Deaths | First death | Gini d30 | Treasury d30 | Villagers' cash | "
            "Fullness | Longest run under €5 | Richest | Food imported | Net trade | "
            "Pass |")  # fmt: skip
    lines = [head, "|" + "---|" * 12]
    for r in rows:
        lines.append(
            f"| {r['run']} | {r['deaths']} | {r['first_death']} | {r['gini']} | "
            f"€{r['treasury']} | €{r['cash']} | {r['fullness']} | {r['poor_run']} d | "
            f"{r['richest']} | {r['imported']} | €{r['net_trade']} | "
            f"{'yes' if r['pass'] else 'no'} |"
        )
    return "\n".join(lines)
