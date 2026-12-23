"""The AI page (plan 28): the provider, the online provider's keys and pace (any
OpenAI-compatible provider, plan 41), local models, the engine.

Keys are never returned in full. Downloads run in the background: poll ``GET /api/ai``.
"""

from __future__ import annotations

from typing import Any, Literal

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from app.agent.llm_service.service import ModelListFailed
from app.agent.local_model_service import get_local_model_manager
from app.agent.local_model_service.service import (
    DownloadFailed,
    EngineFailed,
    EngineNotFound,
    ModelNotInstalled,
)
from app.fleet.runtime_service import get_runtime_manager
from app.foundation.app_settings_service import get_app_settings_manager

__all__ = ["router"]

router = APIRouter(prefix="/api/ai")


# A plain ``def``: reading the hardware may run a program (nvidia-smi), so FastAPI runs it in
# its thread pool and the server stays responsive.
@router.get("")
def status() -> dict[str, Any]:
    return get_runtime_manager().ai_status()


@router.get("/ready")
async def ready() -> dict[str, Any]:
    return get_runtime_manager().ai_ready()


@router.post("/hardware")
def hardware() -> dict[str, Any]:
    """Read the hardware again (Check again)."""
    return get_local_model_manager().hardware(refresh=True)


class ProviderChange(BaseModel):
    ai_provider: Literal["nvidia", "local", "hybrid"] | None = None
    local_thinking: bool | None = None
    hybrid_fail_limit: int | None = Field(None, ge=1, le=50)
    hybrid_window_seconds: int | None = Field(None, ge=10, le=3600)
    hybrid_cooloff_seconds: int | None = Field(None, ge=10, le=7200)


@router.post("/provider")
async def provider(body: ProviderChange) -> dict[str, Any]:
    await get_runtime_manager().set_ai_provider(body.model_dump(exclude_none=True))
    return get_runtime_manager().ai_status()


class NvidiaChange(BaseModel):
    llm_base_url: str | None = None
    llm_model: str | None = None
    llm_rpm: int | None = Field(None, ge=1, le=1000)
    llm_concurrency: int | None = Field(None, ge=1, le=32)
    llm_backoff_seconds: float | None = Field(None, ge=0, le=600)
    llm_max_backoff_seconds: float | None = Field(None, ge=1, le=3600)
    llm_timeout_seconds: float | None = Field(None, ge=5, le=1800)


@router.post("/nvidia")
async def nvidia(body: NvidiaChange, request: Request) -> dict[str, Any]:
    found = get_app_settings_manager().set_values(body.model_dump(exclude_none=True))
    get_runtime_manager().reconfigure_model(request.app.state.settings)
    return found


class NewKey(BaseModel):
    key: str = Field(min_length=8, max_length=400)


class OnlineProvider(BaseModel):
    provider: str = Field(min_length=1, max_length=40)


@router.post("/online/provider")
async def online_provider(body: OnlineProvider, request: Request) -> dict[str, Any]:
    """Plan 41: another online provider. Its own keys, address and model come back."""
    try:
        get_runtime_manager().switch_online_provider(request.app.state.settings, body.provider)
    except KeyError as err:
        raise HTTPException(404, f"no provider called {body.provider}") from err
    return get_runtime_manager().ai_status()


@router.get("/online/models")
async def online_models() -> dict[str, Any]:
    """The models the online provider serves, for the model picker."""
    try:
        return {"models": await get_runtime_manager().list_online_models()}
    except ModelListFailed as err:
        raise HTTPException(502, str(err)) from err


@router.post("/nvidia/keys")
async def add_key(body: NewKey, request: Request) -> dict[str, Any]:
    get_app_settings_manager().add_key(body.key)
    get_runtime_manager().reconfigure_model(request.app.state.settings)
    return get_app_settings_manager().values()


@router.delete("/nvidia/keys/{index}")
async def remove_key(index: int, request: Request) -> dict[str, Any]:
    try:
        get_app_settings_manager().remove_key(index)
    except IndexError as err:
        raise HTTPException(404, "no such key") from err
    get_runtime_manager().reconfigure_model(request.app.state.settings)
    return get_app_settings_manager().values()


@router.post("/nvidia/test")
async def test_keys() -> dict[str, Any]:
    """One cheap request with the configured keys: is the model reachable?"""
    return (await get_runtime_manager().check()).model_dump()


@router.post("/models/{model_id}/download")
async def download(model_id: str) -> dict[str, Any]:
    try:
        return get_local_model_manager().download(model_id)
    except ModelNotInstalled as err:
        raise HTTPException(404, str(err)) from err
    except DownloadFailed as err:
        raise HTTPException(409, str(err)) from err


@router.post("/models/{model_id}/pause")
async def pause(model_id: str) -> dict[str, Any]:
    get_local_model_manager().pause(model_id)
    return {"paused": model_id}


@router.post("/models/{model_id}/cancel")
async def cancel(model_id: str) -> dict[str, Any]:
    await get_local_model_manager().cancel(model_id)
    return {"cancelled": model_id}


@router.post("/models/{model_id}/use")
async def use(model_id: str) -> dict[str, Any]:
    try:
        return await get_runtime_manager().use_local_model(model_id)
    except ModelNotInstalled as err:
        raise HTTPException(404, str(err)) from err
    except EngineNotFound as err:
        raise HTTPException(409, str(err)) from err


@router.delete("/models/{model_id}")
async def remove(model_id: str) -> dict[str, Any]:
    if get_app_settings_manager().values()["local_model"] == model_id:
        raise HTTPException(409, "this model is in use: choose another model first")
    try:
        get_local_model_manager().remove(model_id)
    except ModelNotInstalled as err:
        raise HTTPException(404, str(err)) from err
    return {"removed": model_id}


class AddModel(BaseModel):
    url: str | None = Field(None, max_length=2000)
    path: str | None = Field(None, max_length=2000)


@router.post("/models/add")
async def add(body: AddModel) -> dict[str, Any]:
    local = get_local_model_manager()
    try:
        if body.url:
            return local.download_link(body.url)
        if body.path:
            return local.add_file(body.path)
    except DownloadFailed as err:
        raise HTTPException(409, str(err)) from err
    except ValueError as err:
        raise HTTPException(400, str(err)) from err
    raise HTTPException(400, "give a link or a file path")


class EnginePack(BaseModel):
    pack: Literal["vulkan", "cuda13", "cuda12"] | None = None  # None: the best for this computer


@router.post("/engine/fetch")
async def fetch_engine(body: EnginePack | None = None) -> dict[str, Any]:
    """Download an engine pack (llama-server) into the app's data folder."""
    try:
        return get_runtime_manager().fetch_local_engine(body.pack if body else None)
    except DownloadFailed as err:
        raise HTTPException(409, str(err)) from err


@router.post("/engine/stop")
async def stop_engine() -> dict[str, Any]:
    await get_runtime_manager().stop_local_engine()
    return get_local_model_manager().engine()


@router.post("/engine/bench")
async def bench() -> dict[str, Any]:
    try:
        return await get_local_model_manager().bench()
    except EngineFailed as err:
        raise HTTPException(502, str(err)) from err
