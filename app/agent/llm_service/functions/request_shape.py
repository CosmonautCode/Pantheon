"""Shape a chat request for the online provider (plan 41), at the transport.

The villagers' requests are built once for every provider: with temperature, top_p,
``max_tokens`` and NVIDIA's ``chat_template_kwargs``. A provider that refuses one of them gets a
request without it (see ``presets`` for each provider's profile).
"""

from __future__ import annotations

import json
from typing import Any

import httpx

__all__ = ["shape", "shape_body"]

_SAMPLING = ("temperature", "top_p")


def shape_body(body: dict[str, Any], profile: dict[str, Any]) -> dict[str, Any]:
    """The request body as this provider accepts it. ``body`` is not changed."""
    out = dict(body)
    if not profile.get("sampling", True):
        for field in _SAMPLING:
            out.pop(field, None)
    if not profile.get("template_kwargs", False):
        out.pop("chat_template_kwargs", None)
    wanted = profile.get("max_tokens_field", "max_tokens")
    if wanted != "max_tokens" and "max_tokens" in out:
        out.setdefault(wanted, out.pop("max_tokens"))
    return out


def shape(request: httpx.Request, profile: dict[str, Any]) -> httpx.Request:
    """A chat-completions request rebuilt for the provider. Other requests pass unchanged."""
    if request.method != "POST" or not request.url.path.endswith("/chat/completions"):
        return request
    try:
        body = json.loads(request.content)
    except ValueError:
        return request
    if not isinstance(body, dict):
        return request
    shaped = shape_body(body, profile)
    if shaped == body:
        return request
    headers = {k: v for k, v in request.headers.items() if k.lower() != "content-length"}
    return httpx.Request(request.method, request.url, headers=headers,
                         content=json.dumps(shaped).encode(), extensions=request.extensions)
