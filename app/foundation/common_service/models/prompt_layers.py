"""The nine layers of a turn's system prompt (HyenaBot plan 05, pointed at the village).

Order, top to bottom: soul, rules, tools, where, who, people, memories, recently, todo.
"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

__all__ = ["LAYER_ORDER", "LAYER_TITLES", "ComposedPrompt", "LayerView", "PromptLayers"]

LAYER_ORDER = ("soul", "rules", "tools", "where", "who", "people", "memories", "recently", "todo")
LAYER_TITLES = {
    "soul": "Who you are",
    "rules": "How the village works",
    "tools": "What you can do here",
    "where": "Where you are",
    "who": "Who is engaging you",
    "people": "People you know",
    "memories": "What you remember",
    "recently": "Since your last turn",
    "todo": "Your intentions and commitments",
}


class PromptLayers(BaseModel):
    """Every layer's text, already cut to its budget."""

    model_config = ConfigDict(frozen=True)

    soul: str | None = None
    rules: str | None = None
    tools: str | None = None
    where: str | None = None
    who: str | None = None
    people: str | None = None
    memories: str | None = None
    recently: str | None = None
    todo: str | None = None
    dropped: dict[str, int] = Field(default_factory=dict)  # lines left out, per layer


class LayerView(BaseModel):
    key: str
    title: str
    text: str
    tokens: int
    dropped: int = 0


class ComposedPrompt(BaseModel):
    text: str
    layers: list[LayerView]

    @property
    def tokens(self) -> int:
        return sum(layer.tokens for layer in self.layers)
