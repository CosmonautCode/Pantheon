"""Facade of the relationship domain: trust and feeling between agents."""

from __future__ import annotations

from app.foundation.common_service.models.tools import ToolDef
from app.mind.relationship_service.errors import SentimentUnavailable
from app.mind.relationship_service.functions import deeds as rel_deeds
from app.mind.relationship_service.functions import repute as rel_repute
from app.mind.relationship_service.functions import review as rel_review
from app.mind.relationship_service.functions import score as rel_score
from app.mind.relationship_service.functions import sentiment as rel_sentiment
from app.mind.relationship_service.functions import standing as rel_standing
from app.mind.relationship_service.functions import tools as rel_tools
from app.mind.relationship_service.functions import views as rel_views

__all__ = ["RelationshipManager", "SentimentUnavailable"]


class RelationshipManager:
    """How agents see each other; stateless."""

    def configure(self, sentiment_model: str, *, enabled: bool) -> None:
        rel_sentiment.configure(sentiment_model, enabled=enabled)

    def apply(self, other: str, trust: int, feeling: int, *, kind: str, reason: str,
              round_no: int) -> dict:  # fmt: skip
        return rel_score.apply(other, trust, feeling, kind=kind, reason=reason, round_no=round_no)

    def apply_deed(self, observer: str, other: str, deed: str, *, round_no: int, reason: str,
                   strength: float = 1.0) -> None:  # fmt: skip
        rel_deeds.apply_deed(observer, other, deed, round_no=round_no, reason=reason,
                             strength=strength)  # fmt: skip

    async def sentiment(self, text: str) -> float | None:
        return await rel_sentiment.score_or_none(text)

    def level_of(self, trust: int) -> str:
        return rel_score.level_of(trust)

    def saw(self, other: str, place: str, round_no: int) -> None:
        rel_score.saw(other, place, round_no)

    def row(self, other: str) -> dict:
        return rel_views.row(other)

    def describe(self, other: str, *, full: bool = False) -> str:
        return rel_views.describe(other, full=full)

    def people_lines(self, exclude: set[str]) -> list[str]:
        return rel_views.people_lines(exclude)

    def due_reviews(self) -> list[str]:
        return rel_review.due()

    async def review(self, other: str, round_no: int) -> bool:
        return await rel_review.review(other, round_no)

    def standing(self, slug: str) -> int:
        return rel_standing.standing(slug)

    def all_standing(self) -> dict[str, int]:
        return rel_standing.all_standing()

    def repute_words(self, viewer: str, about: str) -> str:
        """What ``about`` is known for, to ``viewer``: "dishonest, generous", or nothing."""
        return rel_repute.words(viewer, about)

    def repute_tilt(self, viewer: str, about: str) -> float:
        """How ``viewer`` leans in a deal with ``about``, from -0.15 to 0.15."""
        return rel_repute.tilt(viewer, about)

    def village_repute(self) -> dict[str, dict[str, int]]:
        return rel_repute.village()

    def tools(self) -> tuple[ToolDef, ...]:
        return rel_tools.TOOLS
