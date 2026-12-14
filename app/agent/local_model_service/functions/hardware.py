"""This computer: processor, memory, graphics card and free disk (plan 28).

The graphics card comes from ``llama-server --list-devices`` (the devices the engine can use),
else from ``nvidia-smi``. With neither, the computer counts as having no usable card.

Module-level state: the last reading, kept for ``KEEP_SECONDS``.
"""

from __future__ import annotations

import ctypes
import importlib
import os
import platform
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

# A Windows-only module: looked up by name, so this file also loads on other systems.
winreg = importlib.import_module("winreg") if sys.platform == "win32" else None

__all__ = ["KEEP_SECONDS", "detect", "profile", "reset"]

KEEP_SECONDS = 60.0
GB = 1024**3
_CUDA = re.compile(r"CUDA (?:UMD )?Version:\s*(\d+\.\d+)")
_DEVICE = re.compile(r"^\s*(\w+?)(\d+):\s*(.+?)\s*\((\d+)\s*MiB,\s*(\d+)\s*MiB free\)", re.M)
_cache: dict[str, Any] = {}


def reset() -> None:
    _cache.clear()


def _memory() -> tuple[float, float]:
    """Total and free memory in GB."""
    if sys.platform == "win32":

        class _Status(ctypes.Structure):
            _fields_ = [("length", ctypes.c_ulong), ("load", ctypes.c_ulong),
                        ("total", ctypes.c_ulonglong), ("free", ctypes.c_ulonglong),
                        ("page_total", ctypes.c_ulonglong), ("page_free", ctypes.c_ulonglong),
                        ("virtual_total", ctypes.c_ulonglong), ("virtual_free", ctypes.c_ulonglong),
                        ("extended", ctypes.c_ulonglong)]  # fmt: skip

        status = _Status(length=ctypes.sizeof(_Status))
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status))
        return status.total / GB, status.free / GB
    size = os.sysconf("SC_PAGE_SIZE")
    try:
        free = os.sysconf("SC_AVPHYS_PAGES") * size
    except (ValueError, OSError):
        free = 0
    return os.sysconf("SC_PHYS_PAGES") * size / GB, free / GB


def _cpu_name() -> str:
    if winreg is not None:
        try:
            key = winreg.OpenKey(
                winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DESCRIPTION\System\CentralProcessor\0"
            )
            return str(winreg.QueryValueEx(key, "ProcessorNameString")[0]).strip()
        except OSError:
            pass
    return platform.processor() or platform.machine() or "unknown"


def _run(args: list[str]) -> str:
    try:
        flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        done = subprocess.run(args, capture_output=True, text=True, timeout=15, creationflags=flags)
    except (OSError, subprocess.SubprocessError):
        return ""
    return (done.stdout or "") + (done.stderr or "")


def _gpus(engine: Path | None) -> list[dict[str, Any]]:
    if engine is not None:
        found = [{"name": m[2], "backend": m[0], "vram_gb": int(m[3]) / 1024,
                  "free_gb": int(m[4]) / 1024}
                 for m in _DEVICE.findall(_run([str(engine), "--list-devices"]))]  # fmt: skip
        if found:
            return found
    text = _run(["nvidia-smi", "--query-gpu=name,memory.total,memory.free",
                 "--format=csv,noheader,nounits"])  # fmt: skip
    gpus = []
    for line in text.splitlines():
        parts = [p.strip() for p in line.split(",")]
        if len(parts) == 3 and parts[1].isdigit():
            gpus.append({"name": parts[0], "backend": "CUDA", "vram_gb": int(parts[1]) / 1024,
                         "free_gb": int(parts[2]) / 1024})  # fmt: skip
    return gpus


def _cuda() -> float | None:
    """The CUDA version the NVIDIA driver runs, from ``nvidia-smi``. None: no NVIDIA driver."""
    found = _CUDA.search(_run(["nvidia-smi"]))
    return float(found[1]) if found else None


def profile(ram_gb: float, vram_gb: float) -> str:
    """The hardware level the recommendations use."""
    if vram_gb >= 6:
        return "gpu"
    if vram_gb >= 3:
        return "gpu_small"
    if ram_gb >= 15:
        return "cpu"
    if ram_gb >= 7.5:
        return "cpu_small"
    return "too_small"


def detect(folder: Path, engine: Path | None, *, refresh: bool = False) -> dict[str, Any]:
    if not refresh and _cache.get("at", 0) > time.time() - KEEP_SECONDS:
        return dict(_cache["found"])
    total, free = _memory()
    gpus = _gpus(engine)
    best = max(gpus, key=lambda g: g["vram_gb"], default=None)
    if best is not None and "nvidia" in best["name"].lower():
        best = {**best, "cuda": _cuda()}
    folder.mkdir(parents=True, exist_ok=True)
    found = {
        "cpu": _cpu_name(), "threads": os.cpu_count() or 1,
        "ram_gb": round(total, 1), "ram_free_gb": round(free, 1),
        "gpu": best, "gpus": gpus, "disk_free_gb": round(shutil.disk_usage(folder).free / GB, 1),
        "models_folder": str(folder), "engine_found": engine is not None,
        "profile": profile(total, best["vram_gb"] if best else 0.0),
    }  # fmt: skip
    _cache.update(at=time.time(), found=found)
    return dict(found)
