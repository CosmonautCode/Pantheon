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
