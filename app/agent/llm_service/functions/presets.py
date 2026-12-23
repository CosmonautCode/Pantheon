"""The online providers the AI page offers (plan 41): every one speaks the OpenAI chat format.

A preset gives the address, whether a key is needed, a model to start with (only where the id is
a stable name: model ids change often, so the page can list the provider's own) and the request
profile, which says what each provider accepts:

- ``keys``: ``required``, ``optional`` (Custom) or ``none`` (a server on this computer).
- ``sampling``: temperature and top_p. OpenAI's and Anthropic's current models refuse them.
- ``template_kwargs``: ``chat_template_kwargs`` (the thinking switch). NVIDIA only.
- ``max_tokens_field``: OpenAI wants ``max_completion_tokens``, the others ``max_tokens``.
"""

from __future__ import annotations

from typing import Any

__all__ = ["DEFAULT", "PRESETS", "get", "profile", "public"]

DEFAULT = "nvidia"

_OPEN = {"sampling": True, "template_kwargs": False, "max_tokens_field": "max_tokens"}

PRESETS: dict[str, dict[str, Any]] = {
    "nvidia": {
        "name": "NVIDIA", "base_url": "https://integrate.api.nvidia.com/v1", "keys": "required",
        "model": "nvidia/nemotron-3-ultra-550b-a55b", "rpm": 30, "key_hint": "nvapi-...",
        "keys_at": "build.nvidia.com", "local": False,
        "profile": {**_OPEN, "template_kwargs": True},
    },
    "openai": {
        "name": "OpenAI", "base_url": "https://api.openai.com/v1", "keys": "required",
        "model": "", "rpm": 60, "key_hint": "sk-...", "keys_at": "platform.openai.com",
        "local": False,
        "profile": {**_OPEN, "sampling": False, "max_tokens_field": "max_completion_tokens"},
    },
    "gemini": {
        "name": "Google Gemini", "keys": "required",
        "base_url": "https://generativelanguage.googleapis.com/v1beta/openai",
        "model": "", "rpm": 15, "key_hint": "AIza...",
        "keys_at": "aistudio.google.com", "local": False, "profile": dict(_OPEN),
    },
    "anthropic": {
        "name": "Anthropic", "base_url": "https://api.anthropic.com/v1", "keys": "required",
        "model": "claude-opus-5-6", "rpm": 50, "key_hint": "sk-ant-...",
        "keys_at": "platform.claude.com", "local": False,
        "note": "Anthropic's OpenAI-compatible layer is meant for testing, not long-term use.",
        "profile": {**_OPEN, "sampling": False},
    },
    "xai": {
        "name": "xAI", "base_url": "https://api.x.ai/v1", "keys": "required", "model": "",
        "rpm": 60, "key_hint": "xai-...", "keys_at": "console.x.ai", "local": False,
        "profile": dict(_OPEN),
    },
    "deepseek": {
        "name": "DeepSeek", "base_url": "https://api.deepseek.com/v1", "keys": "required",
        "model": "deepseek-chat", "rpm": 60, "key_hint": "sk-...",
        "keys_at": "platform.deepseek.com", "local": False, "profile": dict(_OPEN),
    },
    "mistral": {
        "name": "Mistral", "base_url": "https://api.mistral.ai/v1", "keys": "required",
        "model": "mistral-large-latest", "rpm": 60, "key_hint": "", "keys_at": "console.mistral.ai",
        "local": False, "profile": dict(_OPEN),
    },
    "ollama": {
        "name": "Ollama", "base_url": "http://localhost:11434/v1", "keys": "none",
        "model": "", "rpm": 600, "key_hint": "", "keys_at": "", "local": True,
        "profile": dict(_OPEN),
    },
    "lmstudio": {
        "name": "LM Studio", "base_url": "http://localhost:1234/v1", "keys": "none",
        "model": "", "rpm": 600, "key_hint": "", "keys_at": "", "local": True,
        "profile": dict(_OPEN),
    },
    "custom": {
        "name": "Custom", "base_url": "", "keys": "optional", "model": "", "rpm": 30,
        "key_hint": "", "keys_at": "", "local": False, "profile": dict(_OPEN),
    },
}  # fmt: skip


def get(preset_id: str) -> dict[str, Any]:
    """The preset, or NVIDIA's for an id this version does not know."""
    return PRESETS.get(preset_id, PRESETS[DEFAULT])


def profile(preset_id: str) -> dict[str, Any]:
    return dict(get(preset_id)["profile"])


def public() -> list[dict[str, Any]]:
    """Every preset for the page, in order, without the request profile."""
    return [{"id": k, **{f: v for f, v in p.items() if f != "profile"}} for k, p in PRESETS.items()]
