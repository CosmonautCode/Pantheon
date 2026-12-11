"""Whether a model fits this computer, where it runs, and how long a turn may take (plan 28).

Estimates, marked so until a speed test replaces them:

- memory need = weights + KV cache for the context + ``OVERHEAD_GB``;
- writing speed = memory bandwidth / active weight bytes x ``EFFICIENCY``;
- reading speed (the prompt) from a rate per billion active parameters;
- one turn = ``TURN_REQUESTS`` requests: ``TURN_READ`` prompt tokens read in all (the engine
  keeps the prompt of the turn) and ``TURN_WRITE`` tokens written per request.
"""

from __future__ import annotations

from typing import Any

__all__ = ["assess", "turn_minutes"]

GB = 1024**3
OVERHEAD_GB = 0.6
EFFICIENCY = 0.6
BANDWIDTH_GBS = {"gpu": 250.0, "split": 60.0, "cpu": 45.0}
READ_PER_B = {"gpu": 9000.0, "split": 1500.0, "cpu": 450.0}  # prompt tokens/s x active B
TURN_REQUESTS, TURN_READ, TURN_WRITE, THINK_WRITE = 6, 12000, 150, 900


def turn_minutes(read_tps: float, write_tps: float, thinking: bool = False) -> float:
    written = TURN_REQUESTS * (TURN_WRITE + (THINK_WRITE if thinking else 0))
    return (TURN_READ / max(read_tps, 1.0) + written / max(write_tps, 0.1)) / 60


def _speeds(where: str, model: dict[str, Any]) -> tuple[float, float]:
    active_gb = model["size"] / GB * model["active_b"] / max(model["params_b"], 0.1)
    write = BANDWIDTH_GBS[where] / max(active_gb, 0.1) * EFFICIENCY
    read = READ_PER_B[where] / max(model["active_b"], 0.1)
    return read, write


def _word(need: float, room: float) -> str:
    if room <= 0 or need > room * 0.95:
        return "too_big"
    return "fits" if need <= room * 0.75 else "tight"


def assess(model: dict[str, Any], hw: dict[str, Any]) -> dict[str, Any]:
    """``model``: a catalog entry or an installed one (size, params_b, active_b, layers,
    kv_kb_per_token, context, moe, thinking). ``hw``: ``hardware.detect``."""
    weights = model["size"] / GB
    kv = model.get("kv_kb_per_token") or 64
    context = int(model.get("context") or 16384)
    need = weights + kv * context / 1024 / 1024 + OVERHEAD_GB
    vram = (hw.get("gpu") or {}).get("vram_gb", 0.0)
    ram = hw.get("ram_gb", 0.0)
    layers = int(model.get("layers") or 32)
    if vram and need <= vram * 0.95:
        where, word, flags = "gpu", _word(need, vram), {"gpu_layers": 999}
    elif vram and need <= (vram + ram * 0.7) * 0.95:
        where, word = "split", "tight" if need > (vram + ram * 0.7) * 0.75 else "fits"
        share = max(0.0, (vram - OVERHEAD_GB - kv * context / 1024 / 1024) / weights)
        if model.get("moe"):
            flags = {"gpu_layers": 999, "cpu_moe_layers": max(1, round(layers * (1 - share)))}
        else:
            flags = {"gpu_layers": max(0, int(layers * share))}
    else:
        where, word, flags = "cpu", _word(need, ram * 0.8), {"gpu_layers": 0}
    read, write = _speeds(where, model)
    bench = model.get("bench")
    if bench:  # a speed test on this computer replaces the estimate
        read, write = bench["read_tps"], bench["write_tps"]
    return {
        "runs_on": where, "fit": word, "need_gb": round(need, 1), "context": context,
        "read_tps": round(read), "write_tps": round(write, 1), "tested": bool(bench),
        "turn_minutes": round(turn_minutes(read, write, bool(model.get("thinking"))), 1),
        **flags,
    }  # fmt: skip
