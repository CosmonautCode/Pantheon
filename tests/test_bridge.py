"""Plan 33: the desktop window calls the app through the bridge, with no server and no port."""

from __future__ import annotations

import asyncio
import json
import re

import httpx
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.bridge import Host, dispatch, events
from app.api.routes import pages
from app.config import get_settings
from app.foundation.events_service import get_event_hub
from app.main import build_host, create_app

START_S = 30.0
# A quoted absolute path to a file (not /api/): "/static/menu/menu.js", url(/pantheon.svg).
ABSOLUTE_FILE = re.compile(
    r"""["'`(]/(?!api/)[\w-]+(?:/[\w.-]+)*\.(?:js|css|html|svg|png|jpg|mp3|ico|json)\b"""
)


@pytest.fixture
def host(settings, fake, monkeypatch):
    monkeypatch.setattr("app.main.get_settings", lambda: settings)
    pushed: list[str] = []
    running = build_host(settings, push=pushed.append, ask_path=lambda name: None)
    running.pushed = pushed
    running.start(START_S)
    yield running
    running.stop(START_S)
    get_settings.cache_clear()


def test_a_bridge_call_returns_the_same_status_and_body_as_http(host, settings):
    with TestClient(create_app(settings=settings, owns_world=False)) as client:
        for path in ("/api/health", "/api/world", "/api/settings"):
            over_http = client.get(path)
            through_bridge = host.call("GET", path)
            assert through_bridge["status"] == over_http.status_code
            assert json.loads(through_bridge["body"]) == over_http.json()
    assert host.call("GET", "/api/world")["status"] == 409  # no simulation open on the menu


def test_a_bridge_call_with_a_body_is_validated_like_a_request(host):
    bad = host.call("POST", "/api/settings", '{"ai_tour_done": "maybe"}', "application/json")
    assert bad["status"] == 422
    good = host.call("POST", "/api/settings", '{"ai_tour_done": true}', "application/json")
    assert good["status"] == 200 and json.loads(good["body"])["ai_tour_done"] is True


def test_a_bridge_call_outside_the_api_or_to_the_endless_stream_is_refused(host):
    for path in ("/menu/menu.html", "/", "/api/stream"):
        assert host.call("GET", path)["status"] == 404


async def test_a_route_error_reaches_the_page_as_a_status_not_an_exception():
    app = FastAPI()

    @app.get("/api/broken")
    async def broken() -> dict:
        raise ValueError("the ledger is gone")

    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url=dispatch.BASE_URL) as client:
        answer = await dispatch.send(client, "GET", "/api/broken")
    assert answer["status"] == 500 and "the ledger is gone" in json.loads(answer["body"])["detail"]


async def test_events_reach_the_page_in_batches_not_one_call_each():
    sent: list[str] = []
    hub = get_event_hub()
    before = hub.subscriber_count()
    pump = asyncio.create_task(events.pump(sent.append, interval=0.05))
    await asyncio.sleep(0.01)  # the pump subscribes
    for n in range(3):
        hub.publish("tick", n=n)
    await asyncio.sleep(0.12)
    pump.cancel()
    with pytest.raises(asyncio.CancelledError):
        await pump
    assert len(sent) == 1 and [m["n"] for m in json.loads(sent[0])] == [0, 1, 2]
    await asyncio.sleep(0)
    assert hub.subscriber_count() == before  # a closed window leaves no listener behind


def test_the_event_log_is_saved_where_the_user_chose(tmp_path, monkeypatch):
    target = tmp_path / "log.jsonl"
    chosen: list[str | None] = [str(target)]
    host = Host(FastAPI(), None, push=print, ask_path=lambda name: chosen[0])
    line = '{"kind": "speech"}\n'
    monkeypatch.setattr(host, "call", lambda *a: {"status": 200, "body": line, "type": ""})
    assert host.save_event_log() == {"saved": str(target)}
    assert target.read_text(encoding="utf-8") == line
    chosen[0] = None  # the user cancels the dialog
    assert host.save_event_log() == {"saved": None}


def test_the_short_addresses_open_the_pages_at_their_file_paths(settings, fake, monkeypatch):
    monkeypatch.setattr("app.main.get_settings", lambda: settings)
    with TestClient(create_app(settings=settings), follow_redirects=False) as client:
        assert client.get("/").headers["location"] == pages.MENU
        assert client.get("/sim").headers["location"] == pages.VIEWER
        assert client.get("/desk").headers["location"] == pages.DESK
        assert "transport.js" in client.get(pages.MENU).text
        assert client.get("/transport.js").status_code == 200
    get_settings.cache_clear()


def test_no_page_or_script_uses_an_absolute_path_that_a_file_page_cannot_open():
    """A page opened as a file finds nothing at /static/... or /x.js: every path is relative.
    Calls to /api/ are fine (transport.js sends them through the bridge)."""
    found = []
    for path in pages.WEB_DIR.rglob("*"):
        if path.suffix not in {".html", ".js", ".css"}:
            continue
        text = path.read_text(encoding="utf-8")
        for match in re.finditer(ABSOLUTE_FILE, text):
            found.append(f"{path.relative_to(pages.WEB_DIR)}: {match.group(0)}")
    assert found == []
