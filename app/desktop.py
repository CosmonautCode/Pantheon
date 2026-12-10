"""Pantheon as a desktop app (plan 21): the same servers as ``app.main``, shown in a window of
its own (pywebview, on Windows the Edge WebView2 runtime) instead of a browser tab.

Run it with ``uv run --group desktop python -m app.desktop``. Built into an exe
(``pantheon.spec``), it keeps its data in ``%LOCALAPPDATA%\\Pantheon`` rather than next to the
program, and the model keys are entered in Settings, never shipped inside it.
"""

from __future__ import annotations

import asyncio
import ctypes
import logging
import os
import socket
import sys
import threading
import time
from pathlib import Path

import webview

from app import config
from app import main as app_main

__all__ = ["ICON", "SPLASH", "data_home", "free_port", "run"]

START_TIMEOUT_S = 120.0  # the first start loads the local models, which takes a while
STOP_TIMEOUT_S = 20.0
# The temple logo (scripts/make_icon.py). It is bundled with app/web, so the path works in the exe.
ICON = Path(__file__).resolve().parent / "web" / "pantheon.ico"
APP_ID = "Pantheon.Desktop"  # Windows groups the taskbar button by this, not as python.exe
# Shown while the servers start: the window opens at once, then moves to the app.
SPLASH = """<!DOCTYPE html><html><body style="margin:0;height:100vh;display:flex;
align-items:center;justify-content:center;background:#04080b;color:#d9b56b;
font:600 28px Georgia,serif;letter-spacing:12px">PANTHEON</body></html>"""


def data_home() -> Path | None:
    """Where a built exe keeps its data. None when running from source (the repo's app/data)."""
    if not getattr(sys, "frozen", False):
        return None
    root = Path(os.environ.get("LOCALAPPDATA") or Path.home()) / "Pantheon"
    root.mkdir(parents=True, exist_ok=True)
    return root


def free_port(host: str, preferred: int) -> int:
    """The preferred port if it is free, otherwise any free one (a second copy may be open)."""
    for port in (preferred, 0):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
            try:
                probe.bind((host, port))
            except OSError:
                continue
            return probe.getsockname()[1]
    raise OSError("no free port for the app")


def _wait_until_up(host: str, port: int, window: webview.Window) -> None:
    deadline = time.monotonic() + START_TIMEOUT_S
    while time.monotonic() < deadline:
        try:
            with socket.create_connection((host, port), timeout=1):
                window.load_url(f"http://{host}:{port}/")
                return
        except OSError:
            time.sleep(0.25)
    window.load_html(SPLASH.replace(">PANTHEON<", ">Pantheon could not start<"))


def run() -> None:
    home = data_home()
    if home is not None:  # before the settings are first read
        os.environ.setdefault("PANTHEON_DATA_DIR", str(home))
        os.environ.setdefault("PANTHEON_APP_DATA_DIR", str(home))
    defaults = config.Settings()
    os.environ["PANTHEON_WEB_PORT"] = str(free_port(defaults.WEB_HOST, defaults.WEB_PORT))
    config.get_settings.cache_clear()
    settings = config.get_settings()
    logging.basicConfig(level=settings.LOG_LEVEL, format="%(asctime)s %(levelname)s %(message)s")
    servers = app_main.build_servers(settings)
    worker = threading.Thread(
        target=lambda: asyncio.run(app_main.serve(settings, servers)), name="servers", daemon=True
    )
    worker.start()
    window = webview.create_window(
        "Pantheon", html=SPLASH, width=1440, height=900, min_size=(1280, 720),
        background_color="#04080b",
    )  # fmt: skip
    webview.settings["ALLOW_DOWNLOADS"] = True  # the event log export
    if sys.platform == "win32":  # the taskbar shows the Pantheon icon, not the Python one
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(APP_ID)
    webview.start(_wait_until_up, (settings.WEB_HOST, settings.WEB_PORT, window), icon=str(ICON))
    for server in servers:  # the window is closed: stop the servers and close the simulation
        server.should_exit = True
    worker.join(timeout=STOP_TIMEOUT_S)


if __name__ == "__main__":
    run()
