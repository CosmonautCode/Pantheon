"""Open models' chat templates refuse a system message anywhere but first. A walk during a turn
makes pydantic-ai announce the new tools as a system message: it must go out as user text."""

from __future__ import annotations

from openai import AsyncOpenAI
from pydantic_ai.messages import (
    ModelRequest,
    ModelResponse,
    SystemPromptPart,
    ToolCallPart,
    ToolReturnPart,
    UserPromptPart,
)
from pydantic_ai.models import ModelRequestParameters
from pydantic_ai.providers.openai_compatible import OpenAICompatibleProvider

from app.agent.llm_service.functions import chat_model

NOTICE = "The following tool(s) are now available: `buy_meal`"


def _model():
    client = AsyncOpenAI(api_key="x", base_url="http://127.0.0.1:1/v1")
    return chat_model.build("qwen", OpenAICompatibleProvider("local", openai_client=client))


async def test_a_mid_run_tool_notice_goes_out_as_user_text_after_one_system_message():
    model = _model()
    messages = [
        ModelRequest(parts=[UserPromptPart("Your turn.")], instructions="You are Nell."),
        ModelResponse(parts=[ToolCallPart("go_to", {"place": "cafe"}, tool_call_id="a")]),
        ModelRequest(
            parts=[
                ToolReturnPart("go_to", "You walk.", tool_call_id="a"),
                SystemPromptPart(NOTICE),
            ],
            instructions="You are Nell.",
        ),  # fmt: skip
    ]
    params = ModelRequestParameters()
    sent = await model._map_messages(model.prepare_messages(messages, params), params)
    roles = [m["role"] for m in sent]
    assert roles.count("system") == 1 and roles[0] == "system"
    assert sent[-1] == {"role": "user", "content": f"<system>{NOTICE}</system>"}


def test_leading_system_messages_are_joined_into_one():
    found = chat_model.one_system([{"role": "system", "content": "A"},
                                   {"role": "system", "content": "B"},
                                   {"role": "user", "content": "hi"}])  # fmt: skip
    assert found == [{"role": "system", "content": "A\n\nB"}, {"role": "user", "content": "hi"}]
