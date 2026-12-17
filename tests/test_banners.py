"""The island's banners and flags follow the government type, also when it changes in play."""

from __future__ import annotations

from pathlib import Path

from app.foundation.database_service.repositories import town
from app.world.governance_service import get_governance_manager
from app.world.governance_service.functions import regime
from app.world.governance_service.functions.presets import PRESETS
from app.world.village_service import get_village_manager

WEB = Path(__file__).resolve().parents[1] / "app" / "web"


def _shown() -> set[str]:
    """What the Government page and the map are told."""
    page = get_governance_manager().politics(3)["style"]
    return {page, get_village_manager().snapshot(include_map=False)["government"]}


def test_a_new_republic_flies_its_own_banner(world):
    assert _shown() == {"democracy"}


def test_state_jobs_make_the_banner_communist_until_the_law_is_repealed(world):
    law = town.add_law(None, "state_jobs", "Every job is a state job.", {}, 3)
    regime.set_regime("emergency rule")
    assert _shown() == {"communism"}
    town.end_law(law)
    assert _shown() == {"emergency rule"}


def test_a_coup_changes_the_banner_at_once(world):
    town.add_law(None, "state_jobs", "Every job is a state job.", {}, 3)
    regime.set_regime("dictatorship")
    assert _shown() == {"dictatorship"}


def test_the_communism_preset_has_the_law_the_banner_looks_for():
    kinds = {law["kind"] for law in PRESETS["communism"]["values"]["STARTING_LAWS"]
             if isinstance(law, dict)}  # fmt: skip
    assert "state_jobs" in kinds


def test_the_banner_script_is_loaded_before_what_draws_with_it():
    html = (WEB / "viewer" / "index.html").read_text("utf-8")
    first = html.index("viewer/banners.js")
    assert first < html.index("viewer/buildings.js") and first < html.index("desk/chamber.js")
    script = (WEB / "viewer" / "banners.js").read_text("utf-8")
    assert "communism:" in script and "dictatorship:" in script
