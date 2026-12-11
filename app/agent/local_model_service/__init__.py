"""Local models (plan 28): hardware, recommendations, downloads and the llama-server engine."""

from app.agent.local_model_service.service import LocalModelManager

__all__ = ["LocalModelManager", "get_local_model_manager"]

_manager = LocalModelManager()


def get_local_model_manager() -> LocalModelManager:
    return _manager
