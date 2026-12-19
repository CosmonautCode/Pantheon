"""The chat model both routes use (NVIDIA and the local engine).

Open models' chat templates (Qwen's among them) refuse a system message anywhere but first. A
pydantic-ai run adds one mid-run when the tools change: a villager walks somewhere and that
place's tools appear. ``ChatModel`` sends one system message at the start (the leading ones
joined), and any later one as ``<system>``-tagged user text, which every template takes.
"""

from __future__ import annotations

from typing import Any

from pydantic_ai.models.openai import OpenAIChatModel
from pydantic_ai.providers.openai_compatible import OpenAICompatibleProvider

__all__ = ["ChatModel", "build", "one_system"]


def _text(message: dict[str, Any]) -> str:
    content = message.get("content")
    if isinstance(content, str):
        return content
    return "".join(p.get("text", "") for p in content or [] if isinstance(p, dict))


def one_system(messages: list[Any]) -> list[Any]:
    """The leading system messages joined into one; each later one becomes user text."""
    lead = 0
    while lead < len(messages) and messages[lead].get("role") == "system":
        lead += 1
    out: list[Any] = []
    if lead:
        out.append({"role": "system", "content": "\n\n".join(_text(m) for m in messages[:lead])})
    for message in messages[lead:]:
        if message.get("role") == "system":
            message = {"role": "user", "content": f"<system>{_text(message)}</system>"}
        out.append(message)
    return out


class ChatModel(OpenAIChatModel):
    """An OpenAI-compatible chat model whose requests have at most one system message, first."""

    async def _map_messages(self, messages, model_request_parameters, *, model_settings=None):
        found = await super()._map_messages(
            messages, model_request_parameters, model_settings=model_settings
        )
        return one_system(list(found))


def build(name: str, provider: OpenAICompatibleProvider) -> OpenAIChatModel:
    return ChatModel(name, provider=provider)
