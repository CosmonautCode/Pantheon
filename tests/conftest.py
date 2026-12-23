"""Shared fixtures. SQLite is real (temp files); module-level state is reset per test."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest

from app.agent.llm_service.functions import agent as llm_agent
from app.agent.llm_service.functions import client as llm_client
from app.agent.llm_service.functions import limiter, local_client, provider_log
from app.agent.llm_service.functions import route as llm_route
from app.agent.local_model_service.functions import download as local_download
from app.agent.local_model_service.functions import engine as local_engine
from app.agent.local_model_service.functions import engine_fetch as local_engine_fetch
from app.agent.local_model_service.functions import hardware as local_hardware
from app.agent.tool_service.functions import forms as tool_forms
from app.agent.tool_service.functions import registry as tool_registry
from app.config import Settings, get_settings
from app.fleet.registry_service.functions import store as registry_store
from app.fleet.runtime_service import get_runtime_manager
from app.fleet.runtime_service.functions import wiring
from app.foundation.common_service import agents
from app.foundation.database_service.functions import world_db
from app.foundation.events_service.functions import hub
from app.foundation.sim_settings_service import get_sim_settings_manager
from app.mind.memory_service.functions import vectors as memory_vectors
from app.sim.turn_service.functions import (
    alerts,
    budgets,
    clock_loop,
    extras,
    lanes,
    player,
    reactions,
    scheduler,
)
from tests.fakes import FakeModel


@pytest.fixture(autouse=True)
def _clean_state() -> Iterator[None]:
    yield
    agents.reset_all()
    world_db.reset()
    registry_store.reset()
    hub.reset()
    llm_agent.reset()
    llm_client.reset()
    limiter.reset()
    provider_log.reset()
    llm_route.reset()
    local_client.reset()
    local_download.reset()
    local_engine.reset()
    local_engine_fetch.reset()
    local_hardware.reset()
    tool_registry.reset()
    tool_forms.reset()
    player.reset()
    wiring._wired = False
    extras.reset()
    scheduler.reset_hooks()
    lanes.reset()
    alerts.reset()
    clock_loop.reset()
    reactions.new_round()
    budgets.reset()
    memory_vectors.reset()
    get_settings.cache_clear()


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    return Settings(
        _env_file=None, DATA_DIR=tmp_path / "data", USE_LOCAL_MODELS=False, NVIDIA_API_KEY=None
    )


@pytest.fixture
def fake(monkeypatch) -> FakeModel:
    model = FakeModel()
    monkeypatch.setattr(llm_client, "build_model", model.model)
    return model


@pytest.fixture
def world(settings, fake) -> FakeModel:
    """An opened world of ten villagers, with a scripted model. Rounds are run by the test."""
    get_runtime_manager().open(settings)
    limiter.configure(max_concurrency=4, rpm=100_000)
    return fake


@pytest.fixture
def usual_yield(world) -> None:
    """A world without seasons: work makes its usual amount (plan 39: day 1 is in spring)."""
    get_sim_settings_manager().set_values({"SEASON_DAYS": 0})
