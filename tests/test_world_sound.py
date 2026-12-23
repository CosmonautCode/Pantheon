"""Doc 35 section 9: world sounds are made in the browser but for the zombie groans, play at half
volume until the player changes it on the Settings page, and every new viewer script is loaded."""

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


def test_the_zombie_groans_are_recordings_with_their_licence_beside_them():
    sound = (WEB / "viewer" / "sound.js").read_text("utf-8")
    files = sorted(f.name for f in (WEB / "sounds").glob("*.mp3"))
    assert files == [f"zombie_{n}.mp3" for n in range(1, 7)] and "zombie_${n}.mp3" in sound
    assert "CC0" in (WEB / "sounds" / "CREDITS.md").read_text("utf-8")


def test_world_sounds_start_at_half_volume():
    sound = (WEB / "viewer" / "sound.js").read_text("utf-8")
    settings = (WEB / "menu" / "settings.js").read_text("utf-8")
    assert "DEFAULT = 0.5" in sound and "Number.isFinite(v) ? v : 0.5" in settings


def test_the_settings_page_has_a_world_sound_slider():
    settings = (WEB / "menu" / "settings.js").read_text("utf-8")
    assert 'id="world-sound"' in settings and "pantheon.worldSound" in settings


def test_a_burning_place_makes_no_sound_but_the_fire_bell_still_rings():
    sound = (WEB / "viewer" / "sound.js").read_text("utf-8")
    viewer = (WEB / "viewer" / "viewer.js").read_text("utf-8")
    assert "fire:" not in sound and 'play("fire"' not in viewer
    assert "bell:" in sound and 'fire_alarm: ["bell"]' in viewer


def test_every_sound_plays_once_from_its_event_and_nothing_repeats_on_its_own():
    viewer = (WEB / "viewer" / "viewer.js").read_text("utf-8")
    assert "ambience" not in viewer and viewer.count("WorldSound.play(") == 1
    for kind in ('worked: ["hammer"]', 'aid_landed: ["rotor", "siren"]', 'zombie_here: ["groan"]'):
        assert kind in viewer, kind
