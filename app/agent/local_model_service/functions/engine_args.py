"""The ``llama-server`` command line for one model (plan 28, D1, plans 29 and 30 for speed).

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
    # Dynamic mode (plan 31, D8): N slots answer N requests at the same time. ``-c`` is shared
    # by the slots, so each slot keeps the full turn context. The processor rungs use one slot.
    slots = max(1, int(flags.get("slots", 1))) if rung == 0 else 1
    args = [str(binary), "-m", str(model_path), "--host", "127.0.0.1", "--port", str(port),
            "-c", str(context * slots), "-np", str(slots), "--jinja",
            "--alias", model_id]  # fmt: skip
    if rung >= 1:
        args += ["-ngl", "0"]
    else:
        args += ["-ngl", str(flags.get("gpu_layers", 0))]
        if flags.get("cpu_moe_layers"):
            args += ["--n-cpu-moe", str(flags["cpu_moe_layers"])]
    on_processor = rung >= 1 or not flags.get("gpu_layers")
    if rung < LAST_RUNG:
        args += ["-fa", "on"]
        if not on_processor:  # on a processor q8_0 reads the prompt about 1.7x slower (plan 30)
            args += ["--cache-type-k", "q8_0", "--cache-type-v", "q8_0"]
    if on_processor and flags.get("threads"):
        args += ["-t", str(flags["threads"]), "-tb", str(flags["threads_batch"])]
    # Speed (plan 29). Thinking is the slowest part of a turn: 0 ends it at once.
    args += ["--reasoning-budget", str(flags.get("thinking_budget", 0))]
    # Saved prompts in memory: the next turn reads only what changed, even when the history in
    # the middle has moved on (--cache-reuse moves the matching parts into place).
    args += ["--cache-ram", str(flags.get("cache_ram_mb", 2048)), "--cache-reuse", "256"]
    if flags.get("speculate"):
        args += ["--spec-type", "ngram-mod"]  # guesses from text already in the prompt
    return args
