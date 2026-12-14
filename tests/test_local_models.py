"""Plan 28: local models. Fit and speed, the GGUF header, the installed list, downloads and
the engine. The network and the child process are faked at their I/O boundary."""

from __future__ import annotations

import asyncio
import hashlib
import struct
import zipfile
from pathlib import Path

import httpx
import pytest

from app.agent.local_model_service.functions import (
    download,
    engine,
    engine_fetch,
    fit,
    gguf_meta,
    library,
)

GB = 1024**3
MODEL = {"size": int(5.3 * GB), "params_b": 9.0, "active_b": 9.0, "layers": 32,
         "kv_kb_per_token": 32, "context": 32768, "moe": False, "thinking": False}  # fmt: skip
GPU_8 = {"gpu": {"name": "card", "vram_gb": 8.0}, "ram_gb": 32.0}
NO_GPU = {"gpu": None, "ram_gb": 16.0}


def test_a_model_that_fits_the_card_runs_there():
    found = fit.assess(MODEL, GPU_8)
    assert found["runs_on"] == "gpu" and found["fit"] in ("fits", "tight")
    assert found["gpu_layers"] == 999 and not found["tested"]


def test_a_big_moe_model_splits_its_experts_onto_the_processor():
    big = {**MODEL, "size": 20 * GB, "params_b": 35.0, "active_b": 3.0, "moe": True, "layers": 40}
    found = fit.assess(big, GPU_8)
    assert found["runs_on"] == "split" and found["cpu_moe_layers"] >= 1


def test_without_a_card_a_model_runs_on_the_processor_and_is_slower():
    on_cpu, on_gpu = fit.assess(MODEL, NO_GPU), fit.assess(MODEL, GPU_8)
    assert on_cpu["runs_on"] == "cpu" and on_cpu["gpu_layers"] == 0
    assert on_cpu["turn_minutes"] > on_gpu["turn_minutes"]


def test_a_model_larger_than_memory_is_too_big():
    assert fit.assess({**MODEL, "size": 40 * GB}, {"gpu": None, "ram_gb": 8.0})["fit"] == "too_big"


def test_a_speed_test_replaces_the_estimate():
    found = fit.assess({**MODEL, "bench": {"read_tps": 100, "write_tps": 5.0}}, NO_GPU)
    assert found["tested"] and found["read_tps"] == 100 and found["write_tps"] == 5.0


def _gguf(path: Path, arch="llama", **values: int) -> Path:
    def text(s: str) -> bytes:
        return struct.pack("<Q", len(s)) + s.encode()

    pairs = [text("general.architecture") + struct.pack("<I", 8) + text(arch)]
    pairs += [text(f"{arch}.{k.replace('__', '.')}") + struct.pack("<I", 4) + struct.pack("<I", v)
              for k, v in values.items()]  # fmt: skip
    path.write_bytes(b"GGUF" + struct.pack("<IQQ", 3, 0, len(pairs)) + b"".join(pairs))
    return path


def test_the_gguf_header_gives_the_layers_and_kv_cache(tmp_path):
    meta = gguf_meta.read(_gguf(tmp_path / "m.gguf", block_count=32, context_length=8192,
                                embedding_length=4096, attention__head_count=32,
                                attention__head_count_kv=8))  # fmt: skip
    assert meta["architecture"] == "llama" and meta["block_count"] == 32
    assert gguf_meta.kv_kb_per_token(meta) == 32 * 8 * 256 / 1024


def test_a_file_that_is_not_gguf_is_refused(tmp_path):
    (tmp_path / "x.gguf").write_bytes(b"nope" * 10)
    with pytest.raises(ValueError):
        gguf_meta.read(tmp_path / "x.gguf")


def test_remove_deletes_a_downloaded_file_but_keeps_one_from_elsewhere(tmp_path):
    library.configure(tmp_path / "models")
    (tmp_path / "models" / "a.gguf").write_bytes(b"a")
    elsewhere = tmp_path / "mine.gguf"
    elsewhere.write_bytes(b"b")
    library.add({"id": "a", "file": "a.gguf"})
    library.add({"id": "b", "file": str(elsewhere)})
    assert {m["id"] for m in library.installed()} == {"a", "b"}
    library.remove("a")
    library.remove("b")
    assert not (tmp_path / "models" / "a.gguf").exists() and elsewhere.exists()
    assert library.installed() == []


def _server(data: bytes, seen: list):
    def handle(request: httpx.Request) -> httpx.Response:
        seen.append(request.headers.get("range"))
        start = int(request.headers["range"][6:-1]) if "range" in request.headers else 0
        return httpx.Response(206 if start else 200, content=data[start:])

    return lambda: httpx.AsyncClient(transport=httpx.MockTransport(handle))


async def _finish(model_id: str) -> dict:
    for _ in range(200):
        state = download.states()[model_id]
        if state["state"] in ("done", "failed"):
            return state
        await asyncio.sleep(0.01)
    raise AssertionError("the download never ended")


async def test_a_download_is_checked_and_handed_over(tmp_path, monkeypatch):
    data, seen, done = b"x" * 3000, [], []
    monkeypatch.setattr(download, "make_client", _server(data, seen))
    target = tmp_path / "m.gguf"
    download.start("m", "https://h/m.gguf", target, size=len(data),
                   sha256=hashlib.sha256(data).hexdigest(), on_done=done.append)  # fmt: skip
    assert (await _finish("m"))["state"] == "done"
    assert target.read_bytes() == data and done == [target]


async def test_a_wrong_checksum_fails_and_deletes_the_part(tmp_path, monkeypatch):
    monkeypatch.setattr(download, "make_client", _server(b"y" * 100, []))
    target = tmp_path / "m.gguf"
    download.start("m", "https://h/m.gguf", target, size=100, sha256="0" * 64, on_done=print)
    state = await _finish("m")
    assert state["state"] == "failed" and "SHA-256" in state["error"]
    assert not target.exists() and not target.with_name("m.gguf.part").exists()


async def test_a_paused_download_resumes_from_where_it_stopped(tmp_path, monkeypatch):
    data, seen = b"abcdefghij" * 10, []
    monkeypatch.setattr(download, "make_client", _server(data, seen))
    target = tmp_path / "m.gguf"
    target.with_name("m.gguf.part").write_bytes(data[:40])
    download.start("m", "https://h/m.gguf", target, size=len(data),
                   sha256=hashlib.sha256(data).hexdigest(), on_done=print)  # fmt: skip
    assert (await _finish("m"))["state"] == "done"
    assert seen == ["bytes=40-"] and target.read_bytes() == data


def test_only_one_download_runs_at_a_time(tmp_path, monkeypatch):
    async def go():
        monkeypatch.setattr(download, "make_client", _server(b"z" * 10, []))
        download.start("a", "https://h/a.gguf", tmp_path / "a.gguf", size=10, sha256=None,
                       on_done=print)  # fmt: skip
        with pytest.raises(download.DownloadFailed):
            download.start("b", "https://h/b.gguf", tmp_path / "b.gguf", size=10, sha256=None,
                           on_done=print)  # fmt: skip
        await _finish("a")

    asyncio.run(go())


class _Proc:
    def __init__(self, exits: bool = False):
        self.returncode = 1 if exits else None
        self.stderr = None
        self.ended = asyncio.Event()
        self.args: tuple = ()

    async def wait(self):
        await self.ended.wait()
        return self.returncode

    def terminate(self):
        self.returncode = 0
        self.ended.set()

    kill = terminate


def _fake_engine(monkeypatch, tmp_path, procs, health=True):
    binary = tmp_path / "llama-server.exe"
    binary.write_bytes(b"")
    monkeypatch.setattr(engine, "find_binary", lambda: binary)

    async def make(*args):
        proc = procs.pop(0)
        proc.args = args
        return proc

    async def healthy(url):
        return health

    monkeypatch.setattr(engine, "make_process", make)
    monkeypatch.setattr(engine, "healthy", healthy)


async def test_the_engine_starts_and_tells_its_listeners(tmp_path, monkeypatch):
    proc, seen = _Proc(), []
    _fake_engine(monkeypatch, tmp_path, [proc])
    engine.on_change(lambda state, line: seen.append(state["state"]))
    found = await engine.start("m", tmp_path / "m.gguf", context=8192, flags={"gpu_layers": 999})
    assert found["state"] == "running" and found["url"].startswith("http://127.0.0.1:")
    assert "-ngl" in proc.args and proc.args[proc.args.index("-ngl") + 1] == "999"
    assert seen[0] == "starting" and seen[-1] == "running"
    await engine.stop()
    assert engine.state()["state"] == "stopped" and proc.returncode == 0


async def test_an_engine_that_will_not_start_falls_back_to_the_processor(tmp_path, monkeypatch):
    first, second = _Proc(exits=True), _Proc()
    _fake_engine(monkeypatch, tmp_path, [first, second])
    found = await engine.start("m", tmp_path / "m.gguf", context=8192, flags={"gpu_layers": 999})
    assert found["state"] == "running" and found["rung"] == 1
    assert second.args[second.args.index("-ngl") + 1] == "0"
    await engine.stop()


async def test_with_no_engine_bundled_the_state_says_so(monkeypatch, tmp_path):
    monkeypatch.setattr(engine, "find_binary", lambda: None)
    found = await engine.start("m", tmp_path / "m.gguf", context=8192, flags={})
    assert found["state"] == "failed" and "not installed" in found["error"]


def test_a_fetched_engine_is_unpacked_flat_and_then_found(tmp_path, monkeypatch):
    archive = tmp_path / "llama.zip"
    with zipfile.ZipFile(archive, "w") as zipped:
        zipped.writestr("build/bin/llama-server.exe", b"exe")
        zipped.writestr("build/bin/ggml.dll", b"dll")
        zipped.writestr("../escape.txt", b"no")
    engine_fetch.configure(tmp_path / "engine")
    engine_fetch.install(archive, tmp_path / "engine")
    assert {p.name for p in (tmp_path / "engine").iterdir()} == {
        "llama-server.exe", "ggml.dll", "escape.txt"}  # fmt: skip
    assert not archive.exists() and not (tmp_path / "escape.txt").exists()
    monkeypatch.setenv("PANTHEON_LLAMA_SERVER", "")
    monkeypatch.setattr(engine.shutil, "which", lambda name: None)
    found = engine.find_binary()
    assert found is not None and found.parent == tmp_path / "engine" or "vendor" in str(found)
