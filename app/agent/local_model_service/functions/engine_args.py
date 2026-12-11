"""The ``llama-server`` command line for one model (plan 28, D1, and plan 29 for speed).

The ladder of fallbacks: rung 0 the planned placement, 1 the processor only, 2 the processor
only without the quantised KV cache.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

__all__ = ["LAST_RUNG", "command"]

LAST_RUNG = 2


def command(binary: Path, model_path: Path, model_id: str, port: int, context: int,
            flags: dict[str, Any], rung: int) -> list[str]:  # fmt: skip
    args = [str(binary), "-m", str(model_path), "--host", "127.0.0.1", "--port", str(port),
            "-c", str(context), "-np", "1", "--jinja", "--alias", model_id]  # fmt: skip
    if rung >= 1:
        args += ["-ngl", "0"]
    else:
        args += ["-ngl", str(flags.get("gpu_layers", 0))]
        if flags.get("cpu_moe_layers"):
            args += ["--n-cpu-moe", str(flags["cpu_moe_layers"])]
    if rung < LAST_RUNG:
        args += ["-fa", "on", "--cache-type-k", "q8_0", "--cache-type-v", "q8_0"]
    # Speed (plan 29). Thinking is the slowest part of a turn: 0 ends it at once.
    args += ["--reasoning-budget", str(flags.get("thinking_budget", 0))]
    # Saved prompts in memory: the next turn reads only what changed, even when the history in
    # the middle has moved on (--cache-reuse moves the matching parts into place).
    args += ["--cache-ram", str(flags.get("cache_ram_mb", 2048)), "--cache-reuse", "256"]
    if flags.get("speculate"):
        args += ["--spec-type", "ngram-mod"]  # guesses from text already in the prompt
    return args
