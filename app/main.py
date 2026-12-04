"""Composition root: ``create_app()``. The lifespan opens the world and starts its clock.

Start it with ``uv run python -m app.main``.
"""

from __future__ import annotations

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.api.routes import agents, economy, insight, overseer, pages, simulation, world
from app.config import get_settings
from app.fleet.runtime_service import get_runtime_manager

__all__ = ["create_app", "main"]


@asynccontextmanager
async def _lifespan(app: FastAPI) -> AsyncIterator[None]:
    settings = get_settings()
    logging.basicConfig(level=settings.LOG_LEVEL, format="%(asctime)s %(levelname)s %(message)s")
    app.state.settings = settings
    runtime = get_runtime_manager()
    runtime.open(settings)
    runtime.start(settings)
    try:
        yield
    finally:
        await runtime.close()


def create_app() -> FastAPI:
    app = FastAPI(title="Pantheon", lifespan=_lifespan)
    for module in (world, agents, insight, economy, overseer, simulation, pages):
        app.include_router(module.router)
    app.mount("/static", StaticFiles(directory=pages.WEB_DIR), name="static")
    return app


def main() -> None:
    settings = get_settings()
    uvicorn.run(create_app(), host=settings.WEB_HOST, port=settings.WEB_PORT)


if __name__ == "__main__":
    main()
