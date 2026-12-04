"""The model client, limiter and tool loop (copied from HyenaBot)."""

from app.agent.llm_service.service import LlmManager

__all__ = ["LlmManager", "get_llm_manager"]

_manager = LlmManager()


def get_llm_manager() -> LlmManager:
    return _manager
