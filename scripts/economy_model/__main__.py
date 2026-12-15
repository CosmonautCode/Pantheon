"""``python -m scripts.economy_model``: the calibration, then the results table (markdown)."""

from __future__ import annotations

from . import report, runs, world
from .rules import base_rules

for seed in runs.SEEDS:
    checks = report.calibration(world.run(base_rules(seed=seed)))
    print(f"calibration seed {seed}: {'pass' if all(checks.values()) else checks}")
print()
print(runs.markdown(runs.table()))
