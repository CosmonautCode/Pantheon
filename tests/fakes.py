"""A scripted model: each agent gets its own list of answers, played in order."""

from __future__ import annotations

import itertools
import json
from collections import defaultdict
from typing import Any

from pydantic_ai.messages import ModelMessage, ToolCallPart, ToolReturnPart
from pydantic_ai.models.function import AgentInfo, DeltaToolCall, FunctionModel

from app.foundation.common_service import agents

__all__ = ["FakeModel", "call", "calls"]


def call(tool: str, /, **args: Any) -> ToolCallPart:
    return ToolCallPart(tool_name=tool, args=args)


def calls(*parts: ToolCallPart) -> list[ToolCallPart]:
    return list(parts)


class FakeModel:
    """``script[slug]`` is a list of steps; a step is a list of tool calls or a text.

    After ``end_turn`` the model answers with text, so the next step waits for the next turn.
    """

    def __init__(self, script: dict[str, list[Any]] | None = None, text: str = "done"):
        self.script: dict[str, list[Any]] = defaultdict(list, script or {})
        self.text = text
        self.seen: list[tuple[str | None, AgentInfo]] = []
        self._ids = itertools.count(1)

    async def stream(self, messages: list[ModelMessage], info: AgentInfo):
        slug = agents.current_or_none()
        self.seen.append((slug, info))
        steps = self.script[slug] if slug else []
        ended = any(
            isinstance(p, ToolReturnPart) and p.tool_name == "end_turn"
            for p in getattr(messages[-1], "parts", [])
        )
        step = steps.pop(0) if steps and not ended else self.text
        if isinstance(step, str):
            yield step
            return
        for index, part in enumerate(step):
            yield {
                index: DeltaToolCall(
                    name=part.tool_name,
                    json_args=json.dumps(part.args),
                    tool_call_id=f"c{next(self._ids)}",
                )
            }

    def model(self, *_: object) -> FunctionModel:
        return FunctionModel(stream_function=self.stream, model_name="fake")

    def offered(self, slug: str) -> list[str]:
        """Tool names offered on the agent's last model request."""
        info = [i for s, i in self.seen if s == slug][-1]
        return sorted(t.name for t in info.function_tools)
