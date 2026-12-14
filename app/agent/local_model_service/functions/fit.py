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

__all__ = [
    "DYNAMIC_SLOTS",
    "SLOW_TURN_MINUTES",
    "THINKING_BUDGET",
    "assess",
    "cache_ram_mb",
    "slots",
    "threads",
    "turn_minutes",
]

GB = 1024**3
OVERHEAD_GB = 0.6
EFFICIENCY = 0.6
# Measured (plan 29): Qwen3.5-4B writes 62-69 tok/s on an RTX 4060 with CUDA and about 5 on a
# Ryzen 9 5900X alone, and reads about 3,000 and 60 tok/s.
BANDWIDTH_GBS = {"gpu": 250.0, "split": 60.0, "cpu": 30.0}
READ_PER_B = {"gpu": 9000.0, "split": 1500.0, "cpu": 250.0}  # prompt tokens/s x active B
THINKING_BUDGET = 512  # tokens a thinking model may think per request when thinking is on
SPECULATE_ON = ("gpu",)  # where guessing ahead from the prompt pays (plan 29 measurements)
SLOW_TURN_MINUTES = 2.0  # a model slower than this ranks after faster ones that fit
# One turn, measured: about 4 requests, 6,000-8,000 tokens read fresh, 40 written per request.
# A model that always thinks writes about 1,200 more per request.
TURN_REQUESTS, TURN_READ, TURN_WRITE, THINK_WRITE = 4, 7000, 40, 1200
# A plain transformer reuses the shared prompt start across villagers: about 2,200 tokens read
# fresh per turn (plan 30). Qwen3.5 (hybrid recurrent) resumes only from its last prompt.
TURN_READ_KEPT = 2200
# Requests the engine answers at the same time in dynamic mode (plan 31, D8). Each slot has its
# own context. Provisional: plan 31 task 10 measures 1, 2 and 3 on an RTX 4060.
DYNAMIC_SLOTS = 2


def turn_minutes(read_tps: float, write_tps: float, thinking: bool = False,
                 keeps_prompt: bool = False) -> float:  # fmt: skip
    written = TURN_REQUESTS * (TURN_WRITE + (THINK_WRITE if thinking else 0))
    read = TURN_READ_KEPT if keeps_prompt else TURN_READ
    return (read / max(read_tps, 1.0) + written / max(write_tps, 0.1)) / 60


def _speeds(where: str, model: dict[str, Any]) -> tuple[float, float]:
    active_gb = model["size"] / GB * model["active_b"] / max(model["params_b"], 0.1)
    write = BANDWIDTH_GBS[where] / max(active_gb, 0.1) * EFFICIENCY
    read = READ_PER_B[where] / max(model["active_b"], 0.1)
    return read, write


def cache_ram_mb(ram_gb: float) -> int:
    """Memory for saved prompts: an eighth of the computer's memory, 512 MB to 4 GB."""
    return int(min(4096, max(512, ram_gb * 1024 / 8)))


def threads(logical: int) -> dict[str, int]:
    """Processor threads (plan 30, measured on a 12-core Ryzen 9 5900X): reading the prompt
    gains from every logical core, writing peaks near a quarter of them (memory bandwidth)."""
    return {"threads": max(2, logical // 4), "threads_batch": max(1, logical)}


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
        # On the processor the f16 KV cache reads the prompt about 1.7x faster than q8_0
        # (plan 30), at twice the cache memory.
        need += kv * context / 1024 / 1024
        where, word = "cpu", _word(need, ram * 0.8)
        flags = {"gpu_layers": 0}
    read, write = _speeds(where, model)
    bench = model.get("bench")
    if bench:  # a speed test on this computer replaces the estimate
        read, write = bench["read_tps"], bench["write_tps"]
    return {
        "runs_on": where, "fit": word, "need_gb": round(need, 1), "context": context,
        "read_tps": round(read), "write_tps": round(write, 1), "tested": bool(bench),
        "turn_minutes": round(turn_minutes(read, write, bool(model.get("thinking")),
                                            bool(model.get("keeps_prompt"))), 1),
        "cache_ram_mb": cache_ram_mb(ram), "speculate": where in SPECULATE_ON,
        **threads(int(hw.get("threads") or 1)), **flags,
    }  # fmt: skip


def slots(model: dict[str, Any], hw: dict[str, Any], want: int) -> int:
    """How many of ``want`` slots fit. Only a model wholly on the graphics card gets more than
    one: with the processor in the work, parallel requests only slow each other."""
    if want <= 1 or assess(model, hw)["runs_on"] != "gpu":
        return 1
    weights, vram = model["size"] / GB, (hw.get("gpu") or {}).get("vram_gb", 0.0)
    per_slot = (model.get("kv_kb_per_token") or 64) * int(model.get("context") or 16384) / 1024**2
    for n in range(want, 1, -1):
        if weights + n * per_slot + OVERHEAD_GB <= vram * 0.95:
            return n
    return 1
