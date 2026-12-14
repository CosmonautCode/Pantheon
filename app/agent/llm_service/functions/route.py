"""Which provider takes a request: NVIDIA, the local model, or both (Hybrid, plan 28).

Hybrid runs a circuit breaker on NVIDIA:

    closed --fail_limit failures inside window--> open   (requests go to the local model)
    open   --cool-off ends--> trial                      (one request tries NVIDIA again)
    trial  --success--> closed,  --failure--> open (the cool-off doubles, up to 4 times)

Module-level state: the mode, the limits and the breaker.
"""

from __future__ import annotations

import time
from collections import deque
from typing import Any

from app.agent.llm_service.functions import provider_log

__all__ = [
    "MODES",
    "allow_nvidia",
    "configure",
    "failed",
    "mode",
    "reset",
    "snapshot",
    "succeeded",
    "using",
]

MODES = ("nvidia", "local", "hybrid")
MAX_COOLOFF_FACTOR = 4

_mode = ["nvidia"]
_limits = {"fail_limit": 4, "window": 120.0, "cooloff": 300.0}
_breaker: dict[str, Any] = {"state": "closed", "until": 0.0, "factor": 1}
_failures: deque[float] = deque()


def configure(
    mode_name: str, *, fail_limit: int = 4, window: float = 120.0, cooloff: float = 300.0
) -> None:
    if mode_name not in MODES:
        raise ValueError(f"no provider mode {mode_name!r}")
    if mode_name != _mode[0]:
        reset()
    _mode[0] = mode_name
    _limits.update(fail_limit=max(1, int(fail_limit)), window=float(window), cooloff=float(cooloff))


def reset() -> None:
    _mode[0] = "nvidia"
    _breaker.update(state="closed", until=0.0, factor=1)
    _failures.clear()


def mode() -> str:
    return _mode[0]


def using() -> str:
    """The provider that takes the next request: ``nvidia`` or ``local``."""
    if _mode[0] == "local":
        return "local"
    if _mode[0] == "hybrid" and _breaker["state"] == "open" and time.time() < _breaker["until"]:
        return "local"
    return "nvidia"


def allow_nvidia() -> bool:
    """False while the breaker is open. A cool-off that has ended lets one trial through."""
    if _mode[0] != "hybrid" or _breaker["state"] == "closed":
        return True
    if _breaker["state"] == "trial":
        return False  # one trial at a time; the others go to the local model
    if time.time() < _breaker["until"]:
        return False
    _breaker["state"] = "trial"
    provider_log.add("route", "Hybrid: the cool-off has ended. One request tries NVIDIA again.")
    return True


def failed(reason: str) -> None:
    """One NVIDIA request failed (HTTP 429, a timeout or a server error)."""
    if _mode[0] != "hybrid":
        return
    now = time.time()
    if _breaker["state"] == "trial":
        _breaker["factor"] = min(_breaker["factor"] * 2, MAX_COOLOFF_FACTOR)
        _open(now, f"the trial request failed ({reason})")
        return
    if _breaker["state"] == "open":
        return
    _failures.append(now)
    while _failures and now - _failures[0] > _limits["window"]:
        _failures.popleft()
    if len(_failures) >= _limits["fail_limit"]:
        _open(now, f"{len(_failures)} failures in {int(_limits['window'])} s ({reason})")


def succeeded() -> None:
    if _mode[0] != "hybrid" or _breaker["state"] == "closed":
        return
    if _breaker["state"] == "trial":
        _breaker.update(state="closed", until=0.0, factor=1)
        _failures.clear()
        provider_log.add("route", "Hybrid: NVIDIA answered again. NVIDIA takes the requests.")


def _open(now: float, why: str) -> None:
    seconds = _limits["cooloff"] * _breaker["factor"]
    _breaker.update(state="open", until=now + seconds)
    _failures.clear()
    provider_log.add(
        "route", f"Hybrid: NVIDIA failed: {why}. The local model takes the requests for "
        f"{int(seconds)} s while the keys cool off."
    )  # fmt: skip


def snapshot() -> dict[str, Any]:
    left = max(0.0, _breaker["until"] - time.time()) if _breaker["state"] == "open" else 0.0
    return {"mode": _mode[0], "breaker": _breaker["state"], "cooloff_left": round(left),
            "using": using(), "recent_failures": len(_failures), **_limits}  # fmt: skip
