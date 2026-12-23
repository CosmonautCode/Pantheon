"""Plans 21 and 33: the desktop window's helpers. The window needs a screen, so it is not run."""

from __future__ import annotations

import sys

import pytest

desktop = pytest.importorskip("app.desktop", reason="needs the desktop group (pywebview)")


def test_from_source_the_data_stays_in_the_repo_and_a_built_exe_uses_local_app_data(
    monkeypatch, tmp_path
):
    assert desktop.data_home() is None
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    assert desktop.data_home() == tmp_path / "Pantheon"
    assert (tmp_path / "Pantheon").is_dir()


def test_the_window_icon_is_the_temple_logo_that_ships_with_the_pages():
    assert desktop.ICON.is_file()
    assert desktop.ICON.read_bytes()[:4] == b"\x00\x00\x01\x00"  # a Windows .ico


class FakeWindow:
    """Records what the launcher shows; the real window needs a screen."""

    def __init__(self):
        self.scripts: list[str] = []
        self.urls: list[str] = []
        self.events = type("Events", (), {"loaded": type("Ev", (), {"wait": lambda s: True})()})()

    def run_js(self, script: str) -> None:
        self.scripts.append(script)

    def load_url(self, url: str) -> None:
        self.urls.append(url)

    def expose(self, *functions) -> None:
        self.exposed = [f.__name__ for f in functions]

    def create_file_dialog(self, kind, save_filename: str = ""):
        return ("C:/chosen/" + save_filename,)


def test_the_loading_bar_fills_with_the_modules_loaded_and_waits_for_the_servers_to_finish():
    assert desktop.progress(100, 100, 2700) == 0
    half = desktop.progress(1400, 100, 2700)
    assert 0.4 < half < 0.5
    assert desktop.progress(9999, 100, 2700) < desktop.LOAD_SHARE  # the servers fill the rest


def test_a_failed_start_shows_the_error_in_the_window_instead_of_waiting(
    monkeypatch, tmp_path, settings
):
    def broken(name):
        raise ImportError("No package metadata was found for genai_prices")

    monkeypatch.setattr(desktop.importlib, "import_module", broken)
    window = FakeWindow()
    settings = settings.model_copy(update={"APP_DATA_DIR": tmp_path})
    desktop._boot(window, settings, tmp_path / "pantheon.log", {})
    assert window.urls == []
    assert "genai_prices" in window.scripts[-1] and "pantheonFailed" in window.scripts[-1]
    assert (tmp_path / "startup.json").is_file()  # the next start knows how far the bar goes


class FakeHost:
    """Stands in for the bridge host: the launcher only starts it."""

    def __init__(self, push, ask_path):
        self.push, self.ask_path, self.started = push, ask_path, False

    def call(self, method, path, body=None, content_type=None):
        return {}

    def save_event_log(self):
        return {}

    def save_stats(self):
        return {}

    def save_file(self, name, content):
        return {}

    def save_simulation(self, sim_id):
        return {}

    def open_simulation_file(self):
        return {}

    def start(self, timeout):
        self.started = True


def test_the_window_opens_the_menu_as_a_file_and_calls_the_app_through_the_bridge(
    monkeypatch, tmp_path, settings
):
    made = {}

    def build_host(_settings, *, push, ask_path, ask_open=None):
        made["host"] = FakeHost(push, ask_path)
        return made["host"]

    app_main = type("Main", (), {"build_host": staticmethod(build_host)})
    monkeypatch.setattr(desktop.importlib, "import_module", lambda name: app_main)
    window = FakeWindow()
    settings = settings.model_copy(update={"APP_DATA_DIR": tmp_path})
    state: dict = {}
    desktop._boot(window, settings, tmp_path / "pantheon.log", state)
    host = made["host"]
    assert host.started and state["host"] is host
    assert window.exposed == ["call", "save_event_log", "save_stats", "save_file",
                              "save_simulation", "open_simulation_file"]  # fmt: skip
    assert window.urls == [desktop.MENU.as_uri()] and window.urls[0].startswith("file:")
    host.push('[{"type": "tick"}]')
    assert window.scripts[-1] == 'window.Pantheon && Pantheon.onEvents([{"type": "tick"}])'
    assert host.ask_path("pantheon-events.jsonl") == "C:/chosen/pantheon-events.jsonl"
