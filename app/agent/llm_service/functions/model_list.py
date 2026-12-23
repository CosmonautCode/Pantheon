"""The models an online provider serves (plan 41): ``GET {base_url}/models``, the OpenAI format.

The AI page lists them so a player picks a model id the provider knows, rather than typing one.
"""

from __future__ import annotations

import httpx

from app.agent.llm_service.errors import ModelListFailed

__all__ = ["TIMEOUT_SECONDS", "fetch"]

TIMEOUT_SECONDS = 15.0


async def fetch(base_url: str, api_key: str | None) -> list[str]:
    """The model ids, sorted. Raises ``ModelListFailed`` with a reason to show."""
    if not base_url:
        raise ModelListFailed("No address yet.")
    headers = {"Authorization": f"Bearer {api_key}"} if api_key else {}
    url = base_url.rstrip("/") + "/models"
    try:
        async with httpx.AsyncClient(timeout=TIMEOUT_SECONDS) as client:
            response = await client.get(url, headers=headers)
    except httpx.HTTPError as err:
        raise ModelListFailed(f"Could not reach {base_url}: {type(err).__name__}.") from err
    if response.status_code in (401, 403):
        raise ModelListFailed("The provider refused the key.")
    if not response.is_success:
        raise ModelListFailed(f"The provider answered HTTP {response.status_code}.")
    try:
        data = response.json().get("data", [])
    except (ValueError, AttributeError) as err:
        raise ModelListFailed("The provider's answer is not a model list.") from err
    return sorted({str(m["id"]) for m in data if isinstance(m, dict) and m.get("id")})
