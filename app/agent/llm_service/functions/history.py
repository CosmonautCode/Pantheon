"""Rebuild the model's message history from stored turns (copied from HyenaBot).

Each turn stores the messages it added as JSON, with reasoning parts removed.
"""

from __future__ import annotations

import logging
from collections.abc import Sequence
from dataclasses import replace

from pydantic import ValidationError
from pydantic_ai.messages import (
    ModelMessage,
    ModelMessagesTypeAdapter,
    ModelResponse,
    ThinkingPart,
)

__all__ = ["dump_turn", "rebuild", "reasoning_of"]

logger = logging.getLogger(__name__)


def rebuild(turn_history_json: Sequence[str]) -> list[ModelMessage]:
    messages: list[ModelMessage] = []
    for raw in turn_history_json:
        try:
            messages.extend(ModelMessagesTypeAdapter.validate_json(raw))
        except ValidationError as err:
            logger.warning("Skipping a stored turn whose history does not parse: %s", err)
    return messages


def _strip_thinking(messages: Sequence[ModelMessage]) -> list[ModelMessage]:
    stripped: list[ModelMessage] = []
    for message in messages:
        if isinstance(message, ModelResponse):
            parts = [p for p in message.parts if not isinstance(p, ThinkingPart)]
            message = replace(message, parts=parts)
        stripped.append(message)
    return stripped


def reasoning_of(messages: Sequence[ModelMessage]) -> str | None:
    texts = [
        part.content
        for message in messages
        if isinstance(message, ModelResponse)
        for part in message.parts
        if isinstance(part, ThinkingPart) and part.content
    ]
    return "\n\n".join(texts) or None


def dump_turn(new_messages: Sequence[ModelMessage]) -> str:
    return ModelMessagesTypeAdapter.dump_json(_strip_thinking(new_messages)).decode("utf-8")
