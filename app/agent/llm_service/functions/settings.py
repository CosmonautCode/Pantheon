"""Sampling values to pydantic-ai ``ModelSettings`` for the NVIDIA endpoint."""

from __future__ import annotations

from pydantic_ai.settings import ModelSettings

from app.agent.llm_service.models.generation import Sampling

__all__ = ["to_model_settings"]


def to_model_settings(sampling: Sampling) -> ModelSettings:
    """Thinking is switched through ``chat_template_kwargs``, as in NVIDIA's example."""
    return {
        "temperature": sampling.temperature,
        "top_p": sampling.top_p,
        "max_tokens": sampling.max_tokens,
        "extra_body": {"chat_template_kwargs": {"enable_thinking": sampling.enable_thinking}},
    }
