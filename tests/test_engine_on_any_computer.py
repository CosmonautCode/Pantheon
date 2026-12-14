"""Plan 30: the engine after a crash, its life tied to the app's, and its processor setup."""

from __future__ import annotations

import asyncio
import ctypes
import subprocess
import sys
import time
from ctypes import wintypes
from pathlib import Path

import pytest

from app.agent.local_model_service.functions import (
    child_guard,
    engine,
    engine_args,
    fit,
    library,
)
from app.agent.local_model_service.service import LocalModelManager
from tests.test_local_models import _fake_engine, _Proc

_MODEL = {"size": 2_740_937_888, "params_b": 4.0, "active_b": 4.0, "layers": 32,
          "kv_kb_per_token": 32, "context": 24576, "moe": False, "thinking": False}  # fmt: skip


async def _crash_after(monkeypatch, tmp_path, seconds_running: float) -> dict:
    first, second = _Proc(), _Proc()
    _fake_engine(monkeypatch, tmp_path, [first, second])
    await engine.start("m", tmp_path / "m.gguf", context=8192, flags={"gpu_layers": 999})
    engine._state["started_at"] = int(time.time() - seconds_running)
    first.returncode = 1
    first.ended.set()  # the process dies on its own
    for _ in range(50):
        await asyncio.sleep(0.01)
        if second.args:
            break
    found = engine.state()
    await engine.stop()
    return {**found, "ngl": second.args[second.args.index("-ngl") + 1]}


async def test_a_crash_after_a_steady_run_restarts_on_the_graphics_card(tmp_path, monkeypatch):
    found = await _crash_after(monkeypatch, tmp_path, engine.STEADY_SECONDS + 60)
    assert found["rung"] == 0 and found["ngl"] == "999"


async def test_a_crash_soon_after_a_start_moves_to_the_processor(tmp_path, monkeypatch):
    found = await _crash_after(monkeypatch, tmp_path, 5)
    assert found["rung"] == 1 and found["ngl"] == "0"


async def test_a_second_start_during_a_first_keeps_the_graphics_card(tmp_path, monkeypatch):
    first, second = _Proc(), _Proc()
    _fake_engine(monkeypatch, tmp_path, [first, second])

    async def healthy(url):  # the first engine is still loading when the second start comes
        return bool(second.args)

    monkeypatch.setattr(engine, "healthy", healthy)
    flags = {"gpu_layers": 999}
    older = asyncio.create_task(engine.start("m", tmp_path / "m.gguf", context=8192, flags=flags))
    await asyncio.sleep(0.05)
    found = await engine.start("m", tmp_path / "m.gguf", context=8192, flags=flags)
    await older
    assert found["rung"] == 0 and engine.state()["rung"] == 0
    assert engine.state()["state"] == "running" and second.returncode is None
    assert second.args[second.args.index("-ngl") + 1] == "999"
    await engine.stop()


@pytest.mark.skipif(sys.platform != "win32", reason="job objects are a Windows feature")
def test_the_engine_process_is_held_by_the_apps_job():
    child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)"])
    try:
        assert child_guard.bind(child.pid)
        k = ctypes.WinDLL("kernel32", use_last_error=True)
        k.OpenProcess.restype = wintypes.HANDLE
        handle = k.OpenProcess(0x1000, False, child.pid)  # query limited information
        inside = wintypes.BOOL()
        k.IsProcessInJob(wintypes.HANDLE(handle), None, ctypes.byref(inside))
        k.CloseHandle(wintypes.HANDLE(handle))
        assert inside.value
    finally:
        child.kill()
        child.wait()


def _args(flags: dict, rung: int = 0) -> list[str]:
    return engine_args.command(Path("s"), Path("m.gguf"), "m", 1, 8192, flags, rung)


def test_on_the_processor_the_engine_keeps_a_full_cache_and_splits_its_threads():
    found = fit.assess(_MODEL, {"ram_gb": 32.0, "threads": 24})
    assert found["runs_on"] == "cpu"
    args = _args({k: found[k] for k in ("gpu_layers", "threads", "threads_batch")})
    assert "--cache-type-k" not in args and args[args.index("-fa") + 1] == "on"
    assert args[args.index("-t") + 1] == "6" and args[args.index("-tb") + 1] == "24"


def test_on_the_graphics_card_the_engine_keeps_the_small_cache_and_its_threads():
    found = fit.assess(_MODEL, {"ram_gb": 32.0, "threads": 24, "gpu": {"vram_gb": 8.0}})
    assert found["runs_on"] == "gpu"
    args = _args({k: found[k] for k in ("gpu_layers", "threads", "threads_batch")})
    assert args[args.index("--cache-type-k") + 1] == "q8_0" and "-t" not in args
    fallback = _args({k: found[k] for k in ("gpu_layers", "threads", "threads_batch")}, rung=1)
    assert "--cache-type-k" not in fallback and fallback[fallback.index("-t") + 1] == "6"


def test_the_full_cache_on_the_processor_counts_in_the_memory_need():
    small = fit.assess(_MODEL, {"ram_gb": 32.0, "threads": 8, "gpu": {"vram_gb": 8.0}})
    cpu = fit.assess(_MODEL, {"ram_gb": 32.0, "threads": 8})
    kv_gb = _MODEL["kv_kb_per_token"] * _MODEL["context"] / 1024 / 1024
    assert round(cpu["need_gb"] - small["need_gb"], 1) == round(kv_gb, 1)


def test_a_model_that_keeps_its_prompt_makes_a_shorter_turn_on_the_processor():
    hw = {"ram_gb": 16.0, "threads": 8}
    kept = fit.assess({**_MODEL, "keeps_prompt": True}, hw)
    resumed = fit.assess(_MODEL, hw)
    assert kept["turn_minutes"] < resumed["turn_minutes"]


def test_on_a_processor_alone_the_fastest_good_model_is_recommended_first(monkeypatch, tmp_path):
    library.configure(tmp_path / "models")
    monkeypatch.setattr(LocalModelManager, "hardware", lambda self: {"ram_gb": 16.0, "threads": 8})
    assert LocalModelManager().recommendations()[0]["id"] == "minicpm5-2b"
