"""Composition root: ``create_app()``.

Start it with ``uv run python -m app.main``. A single process serves two uvicorn servers:
the normal read-write UI on ``WEB_PORT`` (8090) and a read-only UI on port 8100.

The world is opened and its clock started exactly once in ``main()`` (read-write server
only), then shared by both servers. The read-only server never advances the clock and
rejects mutating ``/api/*`` calls with ``403``.
"""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.base import BaseHTTPMiddleware

from app.api.routes import agents, economy, insight, overseer, pages, simulation, world
from app.config import Settings, get_settings
from app.fleet.runtime_service import get_runtime_manager

__all__ = ["create_app", "main"]


class ReadOnlyMiddleware(BaseHTTPMiddleware):
    """Reject mutating calls to ``/api/*`` when the app runs read-only."""

    def __init__(self, app, read_only: bool) -> None:
        super().__init__(app)
        self._read_only = read_only

    async def dispatch(self, request: Request, call_next):
        if (
            self._read_only
            and request.method in {"POST", "PATCH", "PUT", "DELETE"}
            and request.url.path.startswith("/api")
        ):
            return JSONResponse({"detail": "read-only"}, status_code=403)
        return await call_next(request)


@asynccontextmanager
async def _lifespan(app: FastAPI) -> AsyncIterator[None]:
    # The world is opened and started once in main(); both servers share it.
    yield


def create_app(settings: Settings | None = None, read_only: bool = False) -> FastAPI:
    if settings is None:
        settings = get_settings()
    app = FastAPI(title="Pantheon", lifespan=_lifespan)
    app.state.settings = settings
    if read_only or settings.READ_ONLY:
        app.add_middleware(ReadOnlyMiddleware, read_only=True)
    for module in (world, agents, insight, economy, overseer, simulation, pages):
        app.include_router(module.router)
    app.mount("/static", StaticFiles(directory=pages.WEB_DIR), name="static")
    return app


def main() -> None:
    normal_settings = get_settings()
    readonly_settings = Settings(READ_ONLY=True, WEB_PORT=8100)

    normal_app = create_app(settings=normal_settings, read_only=False)
    readonly_app = create_app(settings=readonly_settings, read_only=True)

    normal_cfg = uvicorn.Config(
        normal_app,
        host=normal_settings.WEB_HOST,
        port=normal_settings.WEB_PORT,
        log_level="info",
    )
    readonly_cfg = uvicorn.Config(
        readonly_app,
        host=readonly_settings.WEB_HOST,
        port=readonly_settings.WEB_PORT,
        log_level="info",
    )

    async def _run() -> None:
        runtime = get_runtime_manager()
        runtime.open(normal_settings)
        runtime.start(normal_settings)  # exactly one clock: read-write server
        await asyncio.gather(
            uvicorn.Server(normal_cfg).serve(),
            uvicorn.Server(readonly_cfg).serve(),
        )

    try:
        asyncio.run(_run())
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
