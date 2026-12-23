"""The AI page's wiring (plan 28): the provider mode, the local engine and the start gate.

- ``apply``: the saved provider and Hybrid limits go to the LLM domain. Local or Hybrid with a
  chosen model starts the engine in the background. Nothing here stops a running engine: only
  the user's Stop or a switch to NVIDIA does.
- The engine's changes reach the LLM domain through a listener: a running engine becomes the
  local client, a stopped one removes it.
- ``ready``: a simulation may start only when the chosen provider can answer.
"""

from __future__ import annotations

from typing import Any

from app.agent.llm_service import get_llm_manager
from app.agent.local_model_service import get_local_model_manager
from app.agent.local_model_service.service import EngineNotFound, ModelNotInstalled
from app.fleet.runtime_service.functions import rounds, simulations
from app.foundation.app_settings_service import get_app_settings_manager

__all__ = ["HYBRID_KEYS", "apply", "fetch_engine", "list_models", "online_name", "ready",
           "set_provider", "status", "stop_engine", "switch_online", "use"]  # fmt: skip

HYBRID_KEYS = ("hybrid_fail_limit", "hybrid_window_seconds", "hybrid_cooloff_seconds")


def _engine_changed(state: dict[str, Any], line: str | None) -> None:
    llm = get_llm_manager()
    if line:
        llm.log("engine", line)
    if state["state"] == "running" and state["url"]:
        llm.configure_local(f"{state['url']}/v1", state["model"])
    elif state["state"] in ("stopped", "failed"):
        llm.configure_local(None, None)


def _wire() -> None:
    local = get_local_model_manager()
    local.configure(get_app_settings_manager().folder())
    local.on_engine_change(_engine_changed)


def apply() -> None:
    """The saved provider to the LLM domain. Starts the engine when the provider needs it."""
    _wire()
    saved = get_app_settings_manager().values()
    get_llm_manager().configure_route(
        saved["ai_provider"], fail_limit=saved["hybrid_fail_limit"],
        window=saved["hybrid_window_seconds"], cooloff=saved["hybrid_cooloff_seconds"],
    )  # fmt: skip
    if saved["ai_provider"] != "nvidia" and saved["local_model"]:
        try:
            get_local_model_manager().ensure_engine(
                saved["local_model"], thinking=saved["local_thinking"], slots=rounds.wanted_slots()
            )
        except ModelNotInstalled:
            pass  # the model was removed: ``ready`` says so


def _has_key() -> bool:
    """The online provider is set up: its key (or none needed), its address and its model."""
    return get_llm_manager().state().state != "unconfigured"


def online_name() -> str:
    """The online provider's name, for the page's words (plan 41)."""
    return get_llm_manager().preset(get_app_settings_manager().provider())["name"]


def _has_local(saved: dict[str, Any]) -> bool:
    model = saved["local_model"]
    return bool(model) and any(m["id"] == model for m in get_local_model_manager().installed())


def ready() -> dict[str, Any]:
    saved = get_app_settings_manager().values()
    provider, key, local = saved["ai_provider"], _has_key(), _has_local(saved)
    ok = {"nvidia": key, "local": local, "hybrid": key or local}[provider]
    name = online_name()
    needs = get_llm_manager().preset(get_app_settings_manager().provider())["keys"] == "required"
    online = f"Finish the {name} setup ({'key, ' if needs else ''}address and model)"
    why = None if ok else {
        "nvidia": f"{online}, or choose Local and download a model.",
        "local": f"Download a local model and press Use, or choose {name} and set it up.",
        "hybrid": f"{online}, or download a local model.",
    }[provider]  # fmt: skip
    return {"ready": ok, "provider": provider, "why": why, "has_key": key, "has_local": local,
            "online": name}


async def set_provider(values: dict[str, Any]) -> None:
    """``ai_provider`` and the Hybrid limits. NVIDIA alone stops the engine to free memory."""
    app, local = get_app_settings_manager(), get_local_model_manager()
    rethink = (
        "local_thinking" in values and values["local_thinking"] != app.values()["local_thinking"]
    )
    app.set_values(values)
    if values.get("ai_provider") == "nvidia":
        await local.stop_engine()
    elif rethink and local.engine()["state"] in ("running", "starting"):
        await _restart()  # thinking is set when the engine starts
    apply()


async def use(model_id: str) -> dict[str, Any]:
    """Choose the local model and start the engine with it (wait until it serves or fails)."""
    _wire()
    local = get_local_model_manager()
    local.model(model_id)  # raises ModelNotInstalled
    if local.engine()["binary"] is None:
        raise EngineNotFound("The local engine is not installed. Press Download the engine.")
    app = get_app_settings_manager()
    app.set_values({"local_model": model_id})
    return await local.start_engine(
        model_id, thinking=app.values()["local_thinking"], slots=rounds.wanted_slots()
    )


async def _installed() -> None:
    """A new engine pack is in place: a running engine moves to it, else the chosen model
    starts (``apply``)."""
    if get_local_model_manager().engine()["state"] in ("running", "starting"):
        await _restart()
    else:
        apply()


async def _restart() -> None:
    model = get_local_model_manager().engine()["model"]
    if model:
        thinking = get_app_settings_manager().values()["local_thinking"]
        await get_local_model_manager().start_engine(
            model, thinking=thinking, slots=rounds.wanted_slots()
        )


def fetch_engine(pack: str | None = None) -> dict[str, Any]:
    """Download an engine pack (default: the best for this computer)."""
    _wire()
    return get_local_model_manager().fetch_engine(pack, on_installed=_installed)


async def stop_engine() -> None:
    await get_local_model_manager().stop_engine()


def status() -> dict[str, Any]:
    _wire()
    app, llm, local = get_app_settings_manager(), get_llm_manager(), get_local_model_manager()
    saved = app.values()
    return {
        "ready": ready(), "provider": saved["ai_provider"], "local_model": saved["local_model"],
        "local_thinking": saved["local_thinking"], "tour_done": saved["ai_tour_done"],
        "hybrid": {k: saved[k] for k in HYBRID_KEYS}, "route": llm.route(),
        "nvidia": {"keys": _masked_keys(saved), "model": saved["llm_model"],
                   "base_url": saved["llm_base_url"], "rpm": saved["llm_rpm"],
                   "concurrency": saved["llm_concurrency"], "state": llm.state().state,
                   "detail": llm.state().detail, "cooldown_s": llm.usage()["cooldown_s"],
                   "preset": {"id": saved["llm_provider"], **public_preset(saved)}},
        "presets": llm.presets(),
        "hardware": local.hardware(), "recommended": local.recommendations(),
        "installed": local.installed(), "downloads": local.downloads(),
        "engine": local.engine(), "engine_lines": local.engine_lines()[-12:],
        # Round mode (plan 31): shown on this page only inside a simulation.
        "round": rounds.info() if simulations.current()[0] else None,
    }  # fmt: skip


def _masked_keys(saved: dict[str, Any]) -> list[str]:
    provider = saved["llm_provider"]
    if provider == "nvidia":
        return saved["nvidia_keys"]
    return saved["provider_keys"].get(provider, [])


def public_preset(saved: dict[str, Any]) -> dict[str, Any]:
    found = get_llm_manager().preset(saved["llm_provider"])
    return {k: v for k, v in found.items() if k != "profile"}


def switch_online(preset_id: str) -> None:
    """Make ``preset_id`` the online provider (plan 41); its last setup, or the preset's."""
    llm = get_llm_manager()
    if preset_id not in {p["id"] for p in llm.presets()}:
        raise KeyError(preset_id)
    found = llm.preset(preset_id)
    defaults = {"llm_base_url": found["base_url"], "llm_model": found["model"],
                "llm_rpm": found["rpm"]}  # fmt: skip
    get_app_settings_manager().switch_provider(preset_id, defaults)


async def list_models() -> list[str]:
    """The models the online provider serves, asked with its first key."""
    app = get_app_settings_manager()
    keys = app.api_keys()
    base_url = app.values()["llm_base_url"]
    return await get_llm_manager().list_models(base_url, keys[0] if keys else None)
