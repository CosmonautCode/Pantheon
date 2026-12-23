"""Sharing (plan 39, feature 20): a villager, a map or a scenario as one small file, and a whole
simulation as a ``.pantheon`` file. A file from someone else is shown before it is added.

The desktop app reads and writes save files itself (``bridge/host.py``), after the user picks one,
so no page ever names a path on disk. In a browser, the file comes and goes as the request's body.
"""

from __future__ import annotations

import os
import re
import secrets
import tempfile
from pathlib import Path
from typing import Any

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import FileResponse, Response
from pydantic import BaseModel, Field
from starlette.background import BackgroundTask

from app.fleet.runtime_service import get_runtime_manager
from app.fleet.share_service import get_share_manager
from app.fleet.share_service.errors import ShareError

__all__ = ["router"]

router = APIRouter(prefix="/api/share")
_TOKEN = re.compile(r"^[a-f0-9]{32}$")


class Text(BaseModel):
    text: str = Field(min_length=2, max_length=4_000_000)


class Waiting(BaseModel):
    token: str = Field(pattern=_TOKEN.pattern)
    name: str = Field("", max_length=40)


def _refused(err: ShareError) -> HTTPException:
    return HTTPException(422, str(err))


@router.get("/{kind}/{key}")
def share(kind: str, key: str, request: Request) -> Response:
    if kind not in ("agent", "map", "scenario"):
        raise HTTPException(404, f"nothing to share called {kind}")
    try:
        text = get_share_manager().share(request.app.state.settings, kind, key)
    except KeyError as err:
        raise HTTPException(404, str(err)) from err
    return Response(text, media_type="application/json")


@router.post("/look")
def look(body: Text) -> dict[str, Any]:
    try:
        return get_share_manager().look(body.text)
    except ShareError as err:
        raise _refused(err) from err


@router.post("/add")
def add(body: Text, request: Request) -> dict[str, Any]:
    try:
        return get_share_manager().add(request.app.state.settings, body.text)
    except ShareError as err:
        raise _refused(err) from err


def _folder(request: Request, sim_id: str) -> tuple[Path, dict]:
    settings = request.app.state.settings
    found = {s["id"]: s for s in get_runtime_manager().simulations(settings)}
    if sim_id not in found:
        raise HTTPException(404, f"no simulation {sim_id}")
    return settings.SIMS_DIR / sim_id, found[sim_id]


@router.get("/sims/{sim_id}/file")
def export(sim_id: str, request: Request) -> FileResponse:
    """The simulation as one file. A world that is being played is copied as it is now."""
    folder, meta = _folder(request, sim_id)
    handle, name = tempfile.mkstemp(suffix=".pantheon")
    os.close(handle)  # Windows: an open file cannot be written by the zip
    target = Path(name)
    get_share_manager().export_simulation(folder, meta, target)
    return FileResponse(target, filename=f"{sim_id}.pantheon", media_type="application/zip",
                        background=BackgroundTask(target.unlink, missing_ok=True))  # fmt: skip


@router.post("/sims/upload")
async def upload(request: Request) -> dict[str, Any]:
    """The file's bytes as the body. It waits, unopened, until it is added or dropped."""
    token = secrets.token_hex(16)
    path = get_share_manager().holding_place() / f"{token}.pantheon"
    with path.open("wb") as out:
        async for chunk in request.stream():
            out.write(chunk)
    try:
        return {"token": token, **get_share_manager().look_simulation(path)}
    except ShareError as err:
        path.unlink(missing_ok=True)
        raise _refused(err) from err


@router.post("/sims/add")
def add_simulation(body: Waiting, request: Request) -> dict[str, Any]:
    path = get_share_manager().holding_place() / f"{body.token}.pantheon"
    if not path.is_file():
        raise HTTPException(404, "that file is no longer waiting: open it again")
    try:
        meta = get_share_manager().add_simulation(request.app.state.settings, path, body.name)
    except ShareError as err:
        raise _refused(err) from err
    finally:
        path.unlink(missing_ok=True)
    return meta


@router.post("/sims/drop")
def drop(body: Waiting) -> dict[str, Any]:
    (get_share_manager().holding_place() / f"{body.token}.pantheon").unlink(missing_ok=True)
    return {"dropped": True}


