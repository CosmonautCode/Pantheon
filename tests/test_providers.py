"""Plan 41: any OpenAI-compatible provider. Presets, keys kept per provider, requests shaped to
what each provider accepts, and the model list."""

from __future__ import annotations

import json

import httpx
import pytest
from fastapi.testclient import TestClient

from app.agent.llm_service.errors import ModelListFailed
from app.agent.llm_service.functions import client as llm_client
from app.agent.llm_service.functions import limiter as llm_limiter
from app.agent.llm_service.functions import model_list, presets, request_shape
from app.agent.local_model_service.functions import hardware
from app.config import get_settings
from app.foundation.app_settings_service import get_app_settings_manager
from app.main import create_app

BODY = {"model": "m", "messages": [], "temperature": 0.9, "top_p": 0.95, "max_tokens": 4096,
        "chat_template_kwargs": {"enable_thinking": False}}  # fmt: skip


@pytest.fixture
def client(settings, fake, monkeypatch):
    monkeypatch.setattr("app.main.get_settings", lambda: settings)
    monkeypatch.setattr(hardware, "_gpus", lambda engine_path: [])
    with TestClient(create_app(settings=settings, owns_world=False)) as c:
        yield c
    get_settings.cache_clear()


def test_nvidia_gets_every_field_it_knows():
    assert request_shape.shape_body(BODY, presets.profile("nvidia")) == BODY


def test_openai_gets_no_sampling_no_template_switch_and_max_completion_tokens():
    shaped = request_shape.shape_body(BODY, presets.profile("openai"))
    assert "temperature" not in shaped and "top_p" not in shaped
    assert "chat_template_kwargs" not in shaped
    assert shaped["max_completion_tokens"] == 4096 and "max_tokens" not in shaped


def test_anthropic_gets_no_sampling_but_keeps_max_tokens():
    shaped = request_shape.shape_body(BODY, presets.profile("anthropic"))
    assert "temperature" not in shaped and "top_p" not in shaped and shaped["max_tokens"] == 4096


def test_other_providers_keep_sampling_but_lose_nvidias_template_switch():
    for preset in ("gemini", "deepseek", "mistral", "ollama", "lmstudio", "custom"):
        shaped = request_shape.shape_body(BODY, presets.profile(preset))
        assert shaped["temperature"] == 0.9 and "chat_template_kwargs" not in shaped


def test_only_chat_requests_are_reshaped():
    listing = httpx.Request("GET", "https://x.test/v1/models")
    assert request_shape.shape(listing, presets.profile("openai")) is listing
    chat = httpx.Request("POST", "https://x.test/v1/chat/completions", json=BODY)
    sent = json.loads(request_shape.shape(chat, presets.profile("openai")).content)
    assert "temperature" not in sent and sent["max_completion_tokens"] == 4096


async def _send(keys, profile):
    seen = []

    def handler(request):
        seen.append(request)
        return httpx.Response(200, json={"ok": True})

    llm_limiter.configure(max_concurrency=2, rpm=100_000, first_pause=0, key_count=1)
    transport = llm_client._RateLimitedTransport(keys, httpx.MockTransport(handler), profile)
    async with httpx.AsyncClient(transport=transport) as http:
        await http.post("https://x.test/v1/chat/completions", json=BODY,
                        headers={"Authorization": "Bearer none"})  # fmt: skip
    return seen[0]


async def test_a_server_that_takes_no_key_gets_no_authorization_header():
    sent = await _send(("",), presets.profile("ollama"))
    assert "authorization" not in sent.headers


async def test_a_provider_with_a_key_gets_it_and_a_shaped_body():
    sent = await _send(("sk-test",), presets.profile("openai"))
    assert sent.headers["authorization"] == "Bearer sk-test"
    assert "temperature" not in json.loads(sent.content)


def test_each_provider_keeps_its_own_keys_and_model(tmp_path):
    app = get_app_settings_manager()
    app.open(tmp_path / "app.db")
    app.add_key("nvapi-one-two-three-four")
    app.set_values({"llm_model": "my-nvidia-model"})
    app.switch_provider("openai", {"llm_base_url": "https://api.openai.com/v1", "llm_model": ""})
    assert app.api_keys() == [] and app.values()["llm_model"] == ""
    app.add_key("sk-openai-five-six-seven")
    assert app.api_keys() == ["sk-openai-five-six-seven"]
    app.switch_provider("nvidia", {"llm_model": "ignored: nvidia was set up before"})
    assert app.api_keys() == ["nvapi-one-two-three-four"]
    assert app.values()["llm_model"] == "my-nvidia-model"
    assert "sk-openai-five-six-seven" not in str(app.values())


def test_switching_to_ollama_with_a_model_is_ready_without_a_key(client):
    found = client.post("/api/ai/online/provider", json={"provider": "ollama"}).json()
    assert found["nvidia"]["preset"]["name"] == "Ollama"
    assert found["nvidia"]["base_url"] == "http://localhost:11434/v1"
    assert client.get("/api/ai/ready").json()["ready"] is False  # no model chosen yet
    client.post("/api/ai/nvidia", json={"llm_model": "qwen3:4b"})
    ready = client.get("/api/ai/ready").json()
    assert ready["ready"] and ready["online"] == "Ollama"


def test_an_unknown_provider_is_refused(client):
    assert client.post("/api/ai/online/provider", json={"provider": "nope"}).status_code == 404


def _serve(monkeypatch, handler):
    """The provider's answers, at the HTTP boundary."""
    real = httpx.AsyncClient
    fake = lambda **kw: real(transport=httpx.MockTransport(handler), **kw)  # noqa: E731
    monkeypatch.setattr(model_list.httpx, "AsyncClient", fake)


async def test_the_model_list_comes_back_sorted(monkeypatch):
    def handler(request):
        assert request.headers["authorization"] == "Bearer k"
        return httpx.Response(200, json={"data": [{"id": "b"}, {"id": "a"}, {"id": "b"}]})

    _serve(monkeypatch, handler)
    assert await model_list.fetch("https://x.test/v1/", "k") == ["a", "b"]


async def test_a_refused_key_is_said_plainly(monkeypatch):
    _serve(monkeypatch, lambda request: httpx.Response(401))
    with pytest.raises(ModelListFailed, match="refused the key"):
        await model_list.fetch("https://x.test/v1", "bad")
