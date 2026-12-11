"""Plan 29: a faster local engine. The engine pack follows the graphics card, the engine keeps
saved prompts and holds thinking back, and the prompt starts the same for every villager."""

from __future__ import annotations

import asyncio
import hashlib
import io
import zipfile
from pathlib import Path

import httpx
from pydantic_ai.messages import (
    ModelMessagesTypeAdapter,
    ModelRequest,
    ModelResponse,
    TextPart,
    UserPromptPart,
)

from app.agent.llm_service.functions import history
from app.agent.local_model_service.functions import (
    download,
    engine,
    engine_args,
    engine_fetch,
    hardware,
    library,
)
from app.agent.local_model_service.service import LocalModelManager
from app.agent.tool_service.functions import gating, registry
from app.foundation.common_service.models.prompt_layers import ComposedPrompt, LayerView
from app.foundation.common_service.models.tools import ToolDef, TurnView
from app.mind.social_service.functions import layers


def test_an_nvidia_card_gets_the_cuda_pack_its_driver_runs_and_others_get_vulkan():
    assert engine_fetch.best_for({"name": "RTX 4060", "cuda": 13.5}) == "cuda13"
    assert engine_fetch.best_for({"name": "GTX 1080", "cuda": 12.6}) == "cuda12"
    assert engine_fetch.best_for({"name": "GTX 970", "cuda": 11.8}) == "vulkan"
    assert engine_fetch.best_for({"name": "Radeon RX 7600"}) == "vulkan"
    assert engine_fetch.best_for(None) == "vulkan"


def test_the_engine_for_this_card_is_found_before_an_older_one(tmp_path, monkeypatch):
    monkeypatch.setenv("PANTHEON_LLAMA_SERVER", "")
    monkeypatch.setattr(engine.shutil, "which", lambda name: None)
    engine_fetch.configure(tmp_path / "engine")
    (tmp_path / "engine").mkdir()
    (tmp_path / "engine" / "llama-server.exe").write_bytes(b"")  # the first release: Vulkan
    (tmp_path / "engine" / "cuda13").mkdir()
    (tmp_path / "engine" / "cuda13" / "llama-server.exe").write_bytes(b"")
    engine_fetch.prefer("cuda13")
    assert engine_fetch.installed() == ["cuda13", "vulkan"]
    assert engine.find_binary() == tmp_path / "engine" / "cuda13" / "llama-server.exe"
    assert engine_fetch.pack_of(engine.find_binary()) == "cuda13"


def _zip(name: str, data: bytes) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as zipped:
        zipped.writestr(name, data)
    return buffer.getvalue()


async def test_a_two_file_pack_downloads_both_and_the_engine_appears_last(tmp_path, monkeypatch):
    runtime, server = _zip("cudart.dll", b"rt"), _zip("llama-server.exe", b"exe")
    by_name = {"runtime.zip": runtime, "server.zip": server}
    runtime_first: list[bool] = []

    def handle(request: httpx.Request) -> httpx.Response:
        name = request.url.path.rsplit("/", 1)[-1]
        if name == "server.zip":  # the runtime must be in place before the engine arrives
            runtime_first.append((tmp_path / "engine" / "cuda13" / "cudart.dll").is_file())
        return httpx.Response(200, content=by_name[name])

    monkeypatch.setattr(
        download, "make_client", lambda: httpx.AsyncClient(transport=httpx.MockTransport(handle))
    )
    pack = {"name": "test", "cuda": 13.0, "size": len(runtime) + len(server), "files": (
        ("runtime.zip", len(runtime), hashlib.sha256(runtime).hexdigest()),
        ("server.zip", len(server), hashlib.sha256(server).hexdigest()))}  # fmt: skip
    monkeypatch.setitem(engine_fetch.PACKS, "cuda13", pack)
    engine_fetch.configure(tmp_path / "engine")
    installed: list[str] = []
    engine_fetch.fetch("cuda13", lambda: installed.append("yes"))
    assert engine_fetch.fetching()["part"] == 1
    for _ in range(200):
        if installed:
            break
        await asyncio.sleep(0.01)
    assert installed == ["yes"] and runtime_first == [True]
    assert (tmp_path / "engine" / "cuda13" / "llama-server.exe").is_file()
    assert engine_fetch.fetching() == {}


def test_the_engine_holds_thinking_back_keeps_saved_prompts_and_may_guess_ahead():
    args = engine_args.command(
        Path("llama-server"),
        Path("m.gguf"),
        "m",
        1234,
        8192,
        {"gpu_layers": 999, "cache_ram_mb": 1024, "speculate": True},
        0,
    )
    assert args[args.index("--reasoning-budget") + 1] == "0"
    assert args[args.index("--cache-ram") + 1] == "1024" and "--cache-reuse" in args
    assert args[args.index("--spec-type") + 1] == "ngram-mod"
    thinking = engine_args.command(Path("s"), Path("m"), "m", 1, 8192, {"thinking_budget": 512}, 0)
    assert thinking[thinking.index("--reasoning-budget") + 1] == "512"
    assert "--spec-type" not in thinking


def test_the_shared_rules_go_to_the_system_prompt_and_the_rest_to_the_turn():
    views = [LayerView(key=k, title=k.title(), text=f"{k} text", tokens=1)
             for k in ("soul", "rules", "where")]  # fmt: skip
    shared, own = layers.split(ComposedPrompt(text="", layers=views))
    assert shared == "## Rules\nrules text"
    assert own == "## Soul\nsoul text\n\n## Where\nwhere text"


def test_the_stored_history_keeps_the_opening_without_the_turns_context():
    sent = "## Where\nthe square\n\nIt is your turn."
    messages = [ModelRequest(parts=[UserPromptPart(content=sent)]),
                ModelResponse(parts=[TextPart(content="I wait.")])]  # fmt: skip
    stored = ModelMessagesTypeAdapter.validate_json(
        history.dump_turn(messages, sent=sent, keep="It is your turn.")
    )
    assert stored[0].parts[0].content == "It is your turn."
    assert stored[1].parts[0].content == "I wait."


async def _zeta() -> str:
    return ""


async def _alpha() -> str:
    return ""


async def _bake() -> str:
    return ""


def test_every_turn_lists_the_core_tools_first_in_a_fixed_order():
    registry.register([ToolDef(func=_bake, tier="place", places=frozenset({"bakery"})),
                       ToolDef(func=_zeta), ToolDef(func=_alpha)])  # fmt: skip
    view = TurnView(slug="a", round=1, kind="regular", place="bakery", place_open=True)
    assert [d.name for d in gating.for_turn(view)] == ["_alpha", "_zeta", "_bake"]


def test_a_model_that_always_thinks_is_recommended_after_one_that_fits_as_well(
    tmp_path, monkeypatch
):
    gpu = {"gpu": {"name": "RTX 4060", "vram_gb": 8.0, "cuda": 13.5}, "ram_gb": 32.0}
    monkeypatch.setattr(hardware, "detect", lambda folder, engine_path, refresh=False: gpu)
    library.configure(tmp_path / "models")
    found = [m["id"] for m in LocalModelManager().recommendations() if m["fit"] == "fits"]
    assert found.index("qwen3.5-4b") < found.index("qwen3-4b-thinking")
    assert engine_fetch.preferred() == "cuda13"
