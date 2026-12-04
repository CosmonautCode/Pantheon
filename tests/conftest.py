"""Shared fixtures. SQLite is real (temp files); module-level state is reset per test."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest

from app.config import Settings, get_settings
from app.fleet.registry_service.functions import store as registry_store
from app.foundation.common_service import agents
from app.foundation.database_service.functions import world_db
from app.foundation.events_service.functions import hub


@pytest.fixture(autouse=True)
def _clean_state() -> Iterator[None]:
    yield
    agents.reset_all()
    world_db.reset()
    registry_store.reset()
    hub.reset()
    get_settings.cache_clear()


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    return Settings(
        _env_file=None, DATA_DIR=tmp_path / "data", USE_LOCAL_MODELS=False, NVIDIA_API_KEY=None
    )
