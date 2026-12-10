"""Pantheon as a desktop app (plan 21): the same servers as ``app.main``, shown in a window of
its own (pywebview, on Windows the Edge WebView2 runtime) instead of a browser tab.

Run it with ``uv run --group desktop python -m app.desktop``. Built into an exe
(``pantheon.spec``), it keeps its data in ``%LOCALAPPDATA%\\Pantheon`` rather than next to the
program, and the model keys are entered in Settings, never shipped inside it.

The window opens first, with the temple and a loading bar. The app loads behind it, so a
double-click shows something at once (loading the app and its models takes many seconds).
"""

from __future__ import annotations

import asyncio
import ctypes
import importlib
import importlib.util
import json
import logging
import os
import socket
import sys
import threading
import time
import traceback
from pathlib import Path

import webview

from app import config
from app.foundation.common_service import ports, unpacked

# Only the one-file exe has this module: its splash shows while it unpacks
# (pantheon_self_contained.spec). Any other run has none.
_SPLASH_MODULE = "pyi_splash"
pyi_splash = (
    importlib.import_module(_SPLASH_MODULE) if importlib.util.find_spec(_SPLASH_MODULE) else None
)

__all__ = ["ICON", "SPLASH", "data_home", "free_port", "progress", "run"]

START_TIMEOUT_S = 120.0  # the first start loads the local models, which takes a while
STOP_TIMEOUT_S = 20.0
TICK_S = 0.15
MODULES_GUESS = 2600  # modules that app.main loads; each start records the real number
LOAD_SHARE = 0.9  # the bar's share for loading the app; the rest is the servers starting
# In the exe this file runs as a top-level script, so the pages are found from the bundle root.
WEB = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent)) / "app" / "web"
ICON = WEB / "pantheon.ico"  # the temple logo (scripts/make_icon.py)
APP_ID = "Pantheon.Desktop"  # Windows groups the taskbar button by this, not as python.exe
SPLASH = """<!DOCTYPE html><html><head><style>
body{margin:0;height:100vh;display:flex;flex-direction:column;align-items:center;
justify-content:center;gap:18px;background:#04080b;color:#d9b56b;font-family:Georgia,serif}
svg{width:88px;height:88px}h1{margin:0;font:600 30px Georgia,serif;letter-spacing:12px}
.bar{width:340px;height:6px;border-radius:3px;background:#1b2630;overflow:hidden}
.fill{height:100%;width:0;background:#d9b56b;transition:width .2s linear}
.what{font:13px system-ui,sans-serif;color:#8a99a6;min-height:1.4em;text-align:center}
.what.bad{color:#e88a7a;max-width:640px;white-space:pre-wrap}
</style></head><body>@LOGO@<h1>PANTHEON</h1><div class="bar"><div class="fill" id="fill">
</div></div><div class="what" id="what">Loading Pantheon</div><script>
function pantheonProgress(p,w){fill.style.width=(p*100).toFixed(1)+"%";
what.textContent=w+"  "+Math.round(p*100)+"%"}
function pantheonFailed(t){what.className="what bad";what.textContent=t}
</script></body></html>"""


def data_home() -> Path | None:
    """Where a built exe keeps its data. None when running from source (the repo's app/data)."""
    if not getattr(sys, "frozen", False):
        return None
    root = Path(os.environ.get("LOCALAPPDATA") or Path.home()) / "Pantheon"
    root.mkdir(parents=True, exist_ok=True)
    return root


def free_port(host: str, preferred: int) -> int:
    """The preferred port if it is free, otherwise any free one (when the program on it could
    not be stopped)."""
    for port in (preferred, 0):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
            try:
                probe.bind((host, port))
            except OSError:
                continue
            return probe.getsockname()[1]
    raise OSError("no free port for the app")


def progress(loaded: int, base: int, expected: int) -> float:
    """The bar's fill (0 to LOAD_SHARE) after ``loaded`` modules, of ``expected``, from ``base``."""
    part = (loaded - base) / max(1, expected - base)
    return LOAD_SHARE * min(0.98, max(0.0, part))


def _show(window: webview.Window, fill: float, what: str) -> None:
    window.run_js(f"pantheonProgress({fill:.3f}, {json.dumps(what)})")


def _fail(window: webview.Window, log: Path, err: BaseException) -> None:
    logging.getLogger(__name__).error("Pantheon could not start", exc_info=err)
    text = f"Pantheon could not start: {err}\n\nThe details are in {log}"
    window.run_js(f"pantheonFailed({json.dumps(text)})")


def _load_app(window: webview.Window, record: Path):
    """Load app.main while the bar follows the modules it brings in."""
    base = len(sys.modules)
    try:
        expected = int(json.loads(record.read_text(encoding="utf-8"))["modules"])
    except (OSError, ValueError, KeyError, TypeError):
        expected = base + MODULES_GUESS
    loaded = threading.Event()

    def follow() -> None:
        while not loaded.wait(TICK_S):
            _show(window, progress(len(sys.modules), base, expected), "Loading Pantheon")

    threading.Thread(target=follow, name="progress", daemon=True).start()
    try:
        # The one deferred load in the app: it is what lets the window open before it.
        return importlib.import_module("app.main")
    finally:
        loaded.set()
        record.write_text(json.dumps({"modules": len(sys.modules)}), encoding="utf-8")


def _boot(window: webview.Window, settings: config.Settings, log: Path, state: dict) -> None:
    """Load the app, start the servers, then show the app in the window."""
    window.events.loaded.wait()
    if pyi_splash is not None:
        pyi_splash.close()  # the window with its loading bar is up: the unpacking splash goes
    try:
        app_main = _load_app(window, settings.APP_PATH.parent / "startup.json")
        _show(window, LOAD_SHARE, "Starting the servers")
        servers = app_main.build_servers(settings)
    except Exception as err:  # the boundary: a failed start is shown in the window, not lost
        _fail(window, log, err)
        return
    errors: list[BaseException] = []

    def serve() -> None:
        try:
            asyncio.run(app_main.serve(settings, servers))
        except Exception as err:  # reported by the waiting loop below
            errors.append(err)

    state["servers"] = servers
    state["worker"] = worker = threading.Thread(target=serve, name="servers", daemon=True)
    worker.start()
    started = time.monotonic()
    while time.monotonic() - started < START_TIMEOUT_S and worker.is_alive():
        try:
            with socket.create_connection((settings.WEB_HOST, settings.WEB_PORT), timeout=1):
                _show(window, 1.0, "Opening")
                window.load_url(f"http://{settings.WEB_HOST}:{settings.WEB_PORT}/")
                return
        except OSError:
            waited = (time.monotonic() - started) / START_TIMEOUT_S
            _show(
                window,
                LOAD_SHARE + (1 - LOAD_SHARE) * min(0.95, waited * 4),
                "Starting the servers",
            )
            time.sleep(0.25)
    _fail(window, log, errors[0] if errors else TimeoutError("the servers did not answer"))


def _log_file(folder: Path) -> Path:
    """Send all output to a log file. A window app has no console (sys.stdout is None there)."""
    folder.mkdir(parents=True, exist_ok=True)
    log = folder / "pantheon.log"
    if sys.stdout is None or sys.stderr is None:
        stream = open(log, "a", encoding="utf-8", buffering=1)  # open for the whole run
        sys.stdout = sys.stdout or stream
        sys.stderr = sys.stderr or stream
    return log


def _clear_unpacked() -> None:
    """The one-file exe: remove old copies of itself that a crash left in %TEMP%."""
    own = unpacked.own_folder(getattr(sys, "_MEIPASS", None))
    for name in unpacked.clear_orphans(own):
        logging.getLogger(__name__).info("Removed an old unpacked copy: %s", name)


def run() -> None:
    home = data_home()
    if home is not None:  # before the settings are first read
        os.environ.setdefault("PANTHEON_DATA_DIR", str(home))
        os.environ.setdefault("PANTHEON_APP_DATA_DIR", str(home))
    defaults = config.Settings()
    stopped = ports.free(defaults.WEB_HOST, defaults.WEB_PORT)  # e.g. an old copy left running
    os.environ["PANTHEON_WEB_PORT"] = str(free_port(defaults.WEB_HOST, defaults.WEB_PORT))
    config.get_settings.cache_clear()
    settings = config.get_settings()
    log = _log_file(settings.APP_PATH.parent)
    logging.basicConfig(level=settings.LOG_LEVEL, format="%(asctime)s %(levelname)s %(message)s")
    for name in stopped:
        logging.getLogger(__name__).warning(
            "Port %s was in use: stopped %s", defaults.WEB_PORT, name
        )
    sys.excepthook = lambda *exc: traceback.print_exception(*exc)  # into the log, not lost
    threading.Thread(target=_clear_unpacked, name="clear-unpacked", daemon=True).start()
    logo = (WEB / "pantheon.svg").read_text(encoding="utf-8")
    window = webview.create_window(
        "Pantheon", html=SPLASH.replace("@LOGO@", logo), width=1440, height=900,
        min_size=(1280, 720), background_color="#04080b",
    )  # fmt: skip
    webview.settings["ALLOW_DOWNLOADS"] = True  # the event log export
    if sys.platform == "win32":  # the taskbar shows the Pantheon icon, not the Python one
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(APP_ID)
    state: dict = {}
    webview.start(_boot, (window, settings, log, state), icon=str(ICON))
    for server in state.get("servers", []):  # the window is closed: stop the servers
        server.should_exit = True
    if "worker" in state:
        state["worker"].join(timeout=STOP_TIMEOUT_S)


if __name__ == "__main__":
    run()
