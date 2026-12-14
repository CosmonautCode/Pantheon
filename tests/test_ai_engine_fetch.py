"""Plan 28: Download the engine on the AI page. When the files arrive, the old "not installed"
failure goes and the chosen local model starts with no further press."""

from __future__ import annotations

import asyncio
import hashlib
import io
import zipfile

from app.agent.llm_service.functions import local_client
from app.agent.local_model_service import get_local_model_manager
from app.agent.local_model_service.functions import download, engine, engine_fetch, hardware
from app.fleet.runtime_service.functions import ai as runtime_ai
from app.foundation.app_settings_service import get_app_settings_manager
from app.foundation.app_settings_service.functions import store
from tests.test_local_models import _fake_engine, _finish, _gguf, _Proc, _server


def _engine_zip() -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as zipped:
        zipped.writestr("llama-server.exe", b"exe")
    return buffer.getvalue()


async def test_a_fetched_engine_clears_the_old_failure_and_starts_the_chosen_model(
    tmp_path, monkeypatch
):
    monkeypatch.setattr(store, "_path", [None])
    store.configure(tmp_path / "app" / "app.db")
    monkeypatch.setattr(hardware, "_gpus", lambda engine_path: [])
    local = get_local_model_manager()
    local.configure(store.path().parent)
    path = _gguf(
        tmp_path / "tiny.gguf",
        block_count=4,
        context_length=4096,
        embedding_length=256,
        attention__head_count=4,
        attention__head_count_kv=2,
    )
    chosen = local.add_file(str(path))["id"]
    get_app_settings_manager().set_values({"ai_provider": "local", "local_model": chosen})

    monkeypatch.setattr(engine, "find_binary", lambda: None)
    await engine.start(chosen, path, context=4096, flags={})
    assert engine.state()["state"] == "failed"

    data = _engine_zip()
    pack = {"name": "test", "size": len(data),
            "files": (("engine.zip", len(data), hashlib.sha256(data).hexdigest()),)}  # fmt: skip
    monkeypatch.setitem(engine_fetch.PACKS, "vulkan", pack)
    monkeypatch.setattr(download, "make_client", _server(data, []))
    _fake_engine(monkeypatch, tmp_path, [_Proc()])
    runtime_ai.fetch_engine()
    assert (await _finish(engine_fetch.DOWNLOAD_ID))["state"] == "done"
    for _ in range(200):
        if engine.state()["state"] == "running":
            break
        await asyncio.sleep(0.01)

    found = engine.state()
    assert found["state"] == "running" and found["model"] == chosen and found["error"] is None
    assert local_client.ready()
    assert (store.path().parent / "engine" / "vulkan" / "llama-server.exe").is_file()
    await engine.stop()
