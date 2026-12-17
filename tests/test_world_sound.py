"""Doc 35 section 9: world sounds are made in the browser (no files to download), are off until
the player turns them up on the Settings page, and every new viewer script is loaded."""

from __future__ import annotations

from pathlib import Path

WEB = Path(__file__).resolve().parents[1] / "app" / "web"


def test_the_viewer_loads_every_doc_35_script_before_the_viewer():
    html = (WEB / "viewer" / "index.html").read_text("utf-8")
    for name in (
        "wear",
        "open_wear",
        "fire",
        "construction",
        "props",
        "heli",
        "crew",
        "overgrowth",
        "sound",
        "placer",
    ):
        assert f"../viewer/{name}.js" in html, name
        assert html.index(f"../viewer/{name}.js") < html.index("../viewer/viewer.js")


def test_world_sounds_need_no_files_and_start_off():
    sound = (WEB / "viewer" / "sound.js").read_text("utf-8")
    assert "AudioContext" in sound and ".mp3" not in sound and ".ogg" not in sound
    assert "return Number.isFinite(v) ? Math.min(1, Math.max(0, v)) : 0" in sound
    assert not list((WEB).glob("sounds/*"))


def test_the_settings_page_has_a_world_sound_slider():
    settings = (WEB / "menu" / "settings.js").read_text("utf-8")
    assert 'id="world-sound"' in settings and "pantheon.worldSound" in settings
