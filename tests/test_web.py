"""The Viewer and Desk scripts run without errors on real API answers (Node with a stub page)."""

from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.config import get_settings
from app.main import create_app

ROOT = Path(__file__).resolve().parent.parent
PATHS = (
    "/api/world", "/api/world?include_map=false", "/api/agents", "/api/agents/mira",
    "/api/world/events?limit=150", "/api/world/events?limit=400", "/api/relationships/matrix",
    "/api/town", "/api/economy", "/api/metrics", "/api/overseer/inbox", "/api/world/replay",
    "/api/overseer/where", "/api/metrics/history?limit=400", "/api/overseer/world_event_kinds",
    "/api/days", "/api/system", "/api/overseer/sims", "/api/timeline",
    "/api/overseer/scripts/options", "/api/economy", "/api/society", "/api/metrics/breakdowns",
    "/api/world/ending", "/api/overseer/dead", "/api/overseer/newcomers",
    "/api/overseer/buildable", "/api/scenarios/now", "/api/diplomacy", "/api/rumours",
)  # fmt: skip
# Doc 34: an ended world, so the viewer draws the ending popup too.
ENDED = {"ended": True, "round": 230, "day": 9, "reason": "Every villager has died.",
         "stats": {"cards": [{"title": "The run", "rows": [["Days lived", "10"]]}],
                   "charts": {"days": [0, 1], "living": [17, 0], "fullness": [70, 0],
                              "cash": [340, 0]}}}  # fmt: skip

pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")


def _run(which: str, fixtures: Path) -> dict:
    out = subprocess.run(
        ["node", str(ROOT / "tests" / "js" / "smoke.mjs"), which, str(fixtures),
         str(ROOT / "app" / "web")],
        capture_output=True, text=True, timeout=60, check=False,
    )  # fmt: skip
    assert out.returncode == 0, out.stderr
    return json.loads(out.stdout.strip().splitlines()[-1])


def test_the_viewer_and_the_desk_render_without_errors(settings, fake, monkeypatch, tmp_path):
    monkeypatch.setattr("app.main.get_settings", lambda: settings)
    with TestClient(create_app()) as client:
        fixtures = {p: client.get(p).json() for p in PATHS}
    for key in ("/api/world", "/api/world?include_map=false"):
        fixtures[key].update(night=True, boat=True, hour=23, round=3)  # night, boat, past hours
    fixtures["/api/overseer/where"] = {"place": "square"}
    assert fixtures["/api/world/ending"] == {"ended": False}
    fixtures["/api/world/ending"] = ENDED
    get_settings.cache_clear()
    path = tmp_path / "fixtures.json"
    path.write_text(json.dumps(fixtures), encoding="utf-8")
    viewer = _run("viewer", path)
    assert viewer["errors"] == []
    assert viewer["hiddenCanvasPreserved"]
    assert viewer["calls"]["fill"] > 48 * 32  # every tile, then buildings and villagers
    assert viewer["badges"] == 18 and viewer["replayClock"].startswith("REPLAY | Day 1")
    left = viewer["replayLeft"]  # replay ends cleanly: no outline, no bar, the live clock
    assert left["bar"] and not left["body"] and left["button"] == "replay"
    assert not left["clock"].startswith("REPLAY")
    desk = _run("desk", path)
    assert desk["errors"] == []
    assert all(size > 50 for name, size in desk["pages"].items() if name != "World")
    assert desk["pages"]["Insights"] > 300 and desk["pages"]["Overseer"] > 2000
    assert desk["charts"] == 6 * 4 + 5  # every chart of every Insights topic drew


def test_scripts_and_pages_are_revalidated_so_an_update_is_never_half_applied(
    settings, fake, monkeypatch
):
    monkeypatch.setattr("app.main.get_settings", lambda: settings)
    with TestClient(create_app()) as client:
        for path in ("/static/desk/insights.js", "/static/desk/ui.css", "/desk"):
            assert client.get(path).headers["cache-control"] == "no-cache"
    get_settings.cache_clear()


def test_every_helper_that_a_page_takes_from_the_settings_script_is_there():
    """The AI page takes ``call`` and ``esc`` from ``AppSettings`` (menu/settings.js). A name
    that settings.js stops sharing is undefined there, and the page stays blank."""
    web = ROOT / "app" / "web"
    settings_js = (web / "menu" / "settings.js").read_text(encoding="utf-8")
    shared = re.search(r"window\.AppSettings = \{([^}]*)\}", settings_js)
    exported = {name.strip() for name in shared.group(1).split(",")}
    for script in web.rglob("*.js"):
        text = script.read_text(encoding="utf-8")
        for taken in re.findall(r"const \{([^}]*)\} = AppSettings", text):
            missing = {name.strip() for name in taken.split(",")} - exported
            assert not missing, f"{script.name} takes {missing} from AppSettings"
