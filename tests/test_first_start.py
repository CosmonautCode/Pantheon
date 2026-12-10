"""A first start (a new tester's exe): no keys saved anywhere and no simulation open yet."""

from __future__ import annotations

from app.config import Settings
from app.fleet.registry_service.functions import store as registry_store
from app.fleet.runtime_service import get_runtime_manager


def test_a_first_start_with_no_keys_and_no_simulation_reaches_the_main_menu(settings, fake):
    registry_store.reset()  # the main menu: no simulation, so no registry
    get_runtime_manager().reconfigure_model(settings)  # must not need the registry
    assert not registry_store.is_open()


def test_a_key_from_the_environment_is_still_used_before_any_simulation_opens(
    tmp_path, fake, monkeypatch
):
    seen: dict = {}
    monkeypatch.setattr(
        "app.agent.llm_service.functions.client.configure", lambda **kw: seen.update(kw)
    )
    registry_store.reset()
    settings = Settings(
        _env_file=None, DATA_DIR=tmp_path / "data", USE_LOCAL_MODELS=False,
        NVIDIA_API_KEY="nvapi-test",
    )  # fmt: skip
    get_runtime_manager().reconfigure_model(settings)
    assert list(seen["api_keys"]) == ["nvapi-test"]
