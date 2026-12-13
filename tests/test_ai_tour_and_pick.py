"""Plan 30: the AI page marks one Recommended model for this computer, and walks a new player
round the page once (that test is in test_ai_api.py)."""

from __future__ import annotations

from app.agent.local_model_service.functions import fit, library, pick
from app.agent.local_model_service.service import LocalModelManager


def _m(model_id: str, score: int | None, turn: float, fits: str = "fits", size: int = 1) -> dict:
    return {"id": model_id, "probe_score": score, "turn_minutes": turn, "fit": fits, "size": size}


def test_the_fastest_of_the_best_quality_models_is_recommended():
    found = [_m("best", 26, 0.2), _m("close", 25, 0.1), _m("fast", 24, 0.05), _m("weak", 20, 0.01)]
    assert pick.best(found) == "fast"


def test_a_slow_an_untested_or_a_too_big_model_is_not_recommended():
    found = [_m("slow", 28, fit.SLOW_TURN_MINUTES + 1), _m("untested", None, 0.1),
             _m("big", 27, 0.1, "too_big"), _m("ok", 20, 1.0)]  # fmt: skip
    assert pick.best(found) == "ok"
    assert pick.best([_m("untested", None, 0.1)]) is None


def test_a_tight_model_is_recommended_only_when_none_fits_well():
    assert pick.best([_m("tight", 26, 0.1, "tight"), _m("fits", 20, 0.5)]) == "fits"
    assert pick.best([_m("tight", 26, 0.1, "tight")]) == "tight"


def test_exactly_one_model_is_marked_recommended(monkeypatch, tmp_path):
    library.configure(tmp_path / "models")
    for hw in ({"ram_gb": 16.0, "threads": 8},
               {"ram_gb": 32.0, "threads": 24, "gpu": {"vram_gb": 8.0}}):  # fmt: skip
        monkeypatch.setattr(LocalModelManager, "hardware", lambda self, hw=hw: hw)
        marked = [m["id"] for m in LocalModelManager().recommendations() if m["recommended"]]
        assert marked == ["minicpm5-2b"]
