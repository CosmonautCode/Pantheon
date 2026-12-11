"""The model a run uses, from the provider mode (plan 28).

- ``nvidia``: the NVIDIA model.
- ``local``: the local model.
- ``hybrid``: NVIDIA first, the local model when a NVIDIA request fails. The NVIDIA transport
  refuses at once while the breaker is open (``route.allow_nvidia``), so each request then goes
  straight to the local model. With no key, hybrid uses the local model alone.
"""

from __future__ import annotations

from pydantic_ai.models import Model
from pydantic_ai.models.fallback import FallbackModel

from app.agent.llm_service.errors import LlmNotReady
from app.agent.llm_service.functions import client as llm_client
from app.agent.llm_service.functions import local_client
from app.agent.llm_service.functions import route as llm_route

__all__ = ["build", "label"]


def build(model: str | None = None) -> Model:
    """``model``: one villager's own NVIDIA model (D3). The local model has no override."""
    mode = llm_route.mode()
    if mode == "local":
        return local_client.build_model()
    if mode == "nvidia":
        return llm_client.build_model(model)
    try:
        hosted = llm_client.build_model(model)
    except LlmNotReady:
        return local_client.build_model()
    if not local_client.ready():
        return hosted
    return FallbackModel(hosted, local_client.build_model())


def label() -> str:
    """The model that takes the next request, for turn records."""
    if llm_route.using() == "local" and local_client.model_id():
        return f"local:{local_client.model_id()}"
    return llm_client.model_id()
