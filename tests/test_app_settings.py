"""Plan 16 step 2: app settings in app.db; NVIDIA keys encrypted, masked and never returned."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.config import get_settings
from app.foundation.app_settings_service import get_app_settings_manager
from app.foundation.app_settings_service.functions import secrets
from app.main import create_app

KEY = "nvapi-ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"


def test_a_secret_survives_encryption_and_is_not_stored_in_plain_text():
    stored = secrets.encrypt(KEY)
    assert KEY not in stored and secrets.decrypt(stored) == KEY
    assert secrets.mask(KEY).endswith("6789") and KEY not in secrets.mask(KEY)


def test_keys_are_kept_encrypted_and_shown_masked(tmp_path):
    app = get_app_settings_manager()
    app.open(tmp_path / "app.db")
    app.add_key(KEY)
    app.add_key(KEY)  # the same key twice is kept once
    assert app.api_keys() == [KEY]
    assert app.values()["nvidia_keys"] == [secrets.mask(KEY)]
    assert KEY.encode() not in (tmp_path / "app.db").read_bytes()
    app.remove_key(0)
    assert app.api_keys() == []


def test_the_settings_page_never_returns_a_key_in_full(settings, fake, monkeypatch):
    monkeypatch.setattr("app.main.get_settings", lambda: settings)
    with TestClient(create_app(settings=settings)) as client:
        assert client.post("/api/ai/nvidia/keys", json={"key": KEY}).is_success
        shown = client.get("/api/settings").json()
        assert KEY not in str(shown) and shown["nvidia_keys"]
        assert KEY not in str(client.get("/api/ai").json())
        changed = client.post("/api/ai/nvidia", json={"llm_rpm": 12}).json()
        assert changed["llm_rpm"] == 12
        assert client.delete("/api/ai/nvidia/keys/0").is_success
    get_settings.cache_clear()
