"""Plan 21: the desktop window's helpers. The window itself needs a screen, so it is not run."""

from __future__ import annotations

import socket
import sys

import pytest

desktop = pytest.importorskip("app.desktop", reason="needs the desktop group (pywebview)")


def test_the_preferred_port_is_used_when_free_and_another_when_taken():
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        free = probe.getsockname()[1]
    assert desktop.free_port("127.0.0.1", free) == free
    with socket.socket() as taken:
        taken.bind(("127.0.0.1", 0))
        taken.listen()
        busy = taken.getsockname()[1]
        assert desktop.free_port("127.0.0.1", busy) != busy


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
