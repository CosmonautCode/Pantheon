"""Plan 28: the AI page's routes and the gate. A simulation cannot start or open until the
chosen provider can answer."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.agent.llm_service.functions import local_client
from app.agent.local_model_service.functions import engine, hardware
from app.config import get_settings
from app.foundation.app_settings_service import get_app_settings_manager
from app.main import create_app
from tests.test_local_models import _fake_engine, _gguf, _Proc

KEY = "nvapi-test-key-0001"


@pytest.fixture
def client(settings, fake, monkeypatch):
    monkeypatch.setattr("app.main.get_settings", lambda: settings)
    monkeypatch.setattr(hardware, "_gpus", lambda engine_path: [])  # no subprocess in tests
    with TestClient(create_app(settings=settings, owns_world=False)) as c:
        yield c
    get_settings.cache_clear()


def test_with_no_provider_a_new_simulation_is_refused_with_the_set_up_message(client):
    assert client.get("/api/ai/ready").json()["ready"] is False
    reply = client.post("/api/sims", json={"name": "Isle", "map": "mancia", "seed": 1})
    assert reply.status_code == 409
    assert reply.json()["detail"]["code"] == "ai_not_ready"
    assert "set up AI providers" in reply.json()["detail"]["message"]


def test_opening_a_saved_simulation_is_refused_too(client):
    reply = client.post("/api/sims/some-sim/open")
    assert reply.status_code == 409 and reply.json()["detail"]["code"] == "ai_not_ready"


def test_a_key_makes_nvidia_ready(client):
    client.post("/api/ai/nvidia/keys", json={"key": KEY})
    found = client.get("/api/ai/ready").json()
    assert found["ready"] and found["provider"] == "nvidia"


def test_local_needs_an_installed_model_chosen(client, settings, tmp_path, monkeypatch):
    client.post("/api/ai/provider", json={"ai_provider": "local"})
    assert client.get("/api/ai/ready").json()["ready"] is False
    path = _gguf(
        tmp_path / "tiny.gguf",
        block_count=4,
        context_length=4096,
        embedding_length=256,
        attention__head_count=4,
        attention__head_count_kv=2,
    )
    added = client.post("/api/ai/models/add", json={"path": str(path)}).json()
    proc = _Proc()
    _fake_engine(monkeypatch, tmp_path, [proc])
    started = client.post(f"/api/ai/models/{added['id']}/use").json()
    assert started["state"] == "running" and local_client.ready()
    assert client.get("/api/ai/ready").json()["ready"]
    assert client.delete(f"/api/ai/models/{added['id']}").status_code == 409  # in use
    client.post("/api/ai/engine/stop")
    assert engine.state()["state"] == "stopped" and not local_client.ready()


def test_hybrid_is_ready_with_a_key_alone(client):
    client.post("/api/ai/provider", json={"ai_provider": "hybrid", "hybrid_fail_limit": 3})
    assert client.get("/api/ai/ready").json()["ready"] is False
    client.post("/api/ai/nvidia/keys", json={"key": KEY})
    status = client.get("/api/ai").json()
    assert status["ready"]["ready"] and status["route"]["mode"] == "hybrid"
    assert status["hybrid"]["hybrid_fail_limit"] == 3 and status["route"]["fail_limit"] == 3


def test_the_ai_page_lists_recommendations_and_never_shows_a_key(client):
    client.post("/api/ai/nvidia/keys", json={"key": KEY})
    status = client.get("/api/ai").json()
    assert KEY not in str(status)
    first = status["recommended"][0]
    assert {"fit", "runs_on", "turn_minutes"} <= set(first)
    assert status["hardware"]["profile"] in ("cpu", "cpu_small", "too_small")


def test_a_link_that_is_not_a_gguf_file_is_refused(client):
    reply = client.post("/api/ai/models/add", json={"url": "https://example.com/model.bin"})
    assert reply.status_code == 400


def test_an_unknown_provider_is_refused(client):
    assert client.post("/api/ai/provider", json={"ai_provider": "cloud"}).status_code == 422


def test_use_without_the_engine_says_to_download_it(client, tmp_path, monkeypatch):
    monkeypatch.setattr(engine, "find_binary", lambda: None)
    path = _gguf(
        tmp_path / "tiny.gguf",
        block_count=4,
        context_length=4096,
        embedding_length=256,
        attention__head_count=4,
        attention__head_count_kv=2,
    )
    added = client.post("/api/ai/models/add", json={"path": str(path)}).json()
    reply = client.post(f"/api/ai/models/{added['id']}/use")
    assert reply.status_code == 409 and "Download the engine" in reply.json()["detail"]
    assert client.get("/api/ai").json()["engine"]["binary"] is None


def test_the_walk_round_the_ai_page_is_saved_once_done(client):
    assert client.get("/api/ai").json()["tour_done"] is False
    assert client.post("/api/settings", json={"ai_tour_done": True}).status_code == 200
    assert get_app_settings_manager().values()["ai_tour_done"] is True
    assert client.get("/api/ai").json()["tour_done"] is True
