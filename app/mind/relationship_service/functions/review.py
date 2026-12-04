"""Every few interactions, the model rereads a relationship and adjusts it (HyenaBot's review).

Runs as background work at low priority. The answer is one JSON object; a bad answer changes
nothing.
"""

from __future__ import annotations

import json
import logging
import re

from app.agent.llm_service import get_llm_manager
from app.agent.llm_service.service import GenerationRequest, LlmError, Sampling
from app.foundation.common_service import agents
from app.foundation.database_service.repositories import relationships
from app.mind.relationship_service.functions import score

__all__ = ["REVIEW_EVERY", "due", "review"]

logger = logging.getLogger(__name__)
REVIEW_EVERY = 10
_JSON = re.compile(r"\{.*\}", re.DOTALL)
_INSTRUCTIONS = (
    "You are {name}, a villager. Reread how things stand with another villager and decide "
    "how you now feel. Answer with ONE JSON object only: "
    '{{"trust_delta": int from -10 to 10, "feeling_delta": int from -10 to 10, '
    '"opinion": "one short sentence in your own voice"}}'
)


def due() -> list[str]:
    """Others the current agent should review now."""
    return [r["other"] for r in relationships.all_rows() if r["since_review"] >= REVIEW_EVERY]


def _summary(other: str) -> str:
    row = relationships.get(other) or {}
    lines = [
        f"Villager: {agents.name_of(other)}. Trust {row.get('trust')}, feeling "
        f"{row.get('feeling')}, level {row.get('level')}. Opinion: {row.get('opinion') or '-'}",
        "Recent things between you:",
    ]
    lines += [f"- {e['kind']}: {e['reason']}" for e in relationships.events_with(other, 15)]
    return "\n".join(lines)


async def review(other: str, round_no: int) -> bool:
    """Review the current agent's view of ``other``. Returns True when it changed."""
    me = agents.profile()
    request = GenerationRequest(
        user_text=_summary(other),
        instructions=_INSTRUCTIONS.format(name=me.name),
        sampling=Sampling(temperature=0.4, max_tokens=300),
        retry_rate_limit=False,
    )
    relationships.update(other, since_review=0)
    try:
        result = await get_llm_manager().generate(request)
        match = _JSON.search(result.output_text)
        data = json.loads(match.group(0)) if match else {}
    except (LlmError, ValueError) as err:
        logger.warning("Review of %s by %s failed: %s", other, me.slug, err)
        return False
    trust = max(-10, min(10, int(data.get("trust_delta", 0))))
    feeling = max(-10, min(10, int(data.get("feeling_delta", 0))))
    score.apply(other, trust, feeling, kind="review", reason="thought it over",
                round_no=round_no, interaction=False)  # fmt: skip
    if isinstance(data.get("opinion"), str):
        relationships.update(other, opinion=data["opinion"][:200])
    return True
