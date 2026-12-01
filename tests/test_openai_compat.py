"""Arm C's adapter: Stage 9's port over OpenAI-compatible chat, checked against recorded-shape replies."""

from __future__ import annotations

import json

import httpx
import pytest
from app.ports.model_provider import (
    MODEL_DONE,
    MODEL_TRUNCATED,
    MODEL_WANTS_TOOLS,
    AssistantMessage,
    ProviderRejected,
    ProviderUnavailable,
    ToolResult,
    ToolResults,
    ToolSpec,
    UserMessage,
)

from arms.c_selfhost.openai_compat import OpenAICompatibleModel

TOOL = ToolSpec("get_stay", "a stay", {"type": "object", "properties": {"stay_id": {"type": "string"}}})


def _model(handler) -> tuple[OpenAICompatibleModel, list[dict]]:
    seen: list[dict] = []

    def wrapped(request: httpx.Request) -> httpx.Response:
        seen.append(json.loads(request.content))
        return handler(request)

    client = httpx.Client(transport=httpx.MockTransport(wrapped))
    return OpenAICompatibleModel("http://backend", "local-model", api_key="k", client=client), seen


def _reply(message: dict, finish: str = "tool_calls") -> httpx.Response:
    return httpx.Response(200, json={"choices": [{"message": message, "finish_reason": finish}],
                                     "usage": {"prompt_tokens": 11, "completion_tokens": 5}})  # fmt: skip


def test_tool_call_round_trip() -> None:
    call = {"id": "c1", "type": "function", "function": {"name": "get_stay", "arguments": '{"stay_id": "BR-1"}'}}
    model, seen = _model(lambda _r: _reply({"role": "assistant", "content": None, "tool_calls": [call]}))
    turn = model.complete("system prompt", [UserMessage("hi")], [TOOL], 100, 5.0)
    assert turn.stop_reason == MODEL_WANTS_TOOLS
    assert turn.tool_calls[0].name == "get_stay" and turn.tool_calls[0].arguments == {"stay_id": "BR-1"}
    assert (turn.usage.input_tokens, turn.usage.output_tokens) == (11, 5)
    sent = seen[0]
    assert sent["messages"][0] == {"role": "system", "content": "system prompt"}
    assert sent["tools"][0]["function"]["parameters"] == TOOL.input_schema and sent["tool_choice"] == "auto"
    # the next turn sends the assistant message back unchanged, then one tool message per result
    model.complete("s", [UserMessage("hi"), AssistantMessage(turn), ToolResults((ToolResult("c1", "{}"),))], [TOOL],
                   100, 5.0)  # fmt: skip
    assert seen[1]["messages"][2]["tool_calls"] == [call]
    assert seen[1]["messages"][3] == {"role": "tool", "tool_call_id": "c1", "content": "{}"}


def test_bad_tool_arguments_are_counted_not_crashed() -> None:
    call = {"id": "c1", "type": "function", "function": {"name": "get_stay", "arguments": "{not json"}}
    model, _ = _model(lambda _r: _reply({"role": "assistant", "tool_calls": [call]}, "stop"))
    turn = model.complete("s", [UserMessage("x")], [TOOL], 100, 5.0)
    assert turn.tool_calls[0].arguments == {} and model.parse_failures == 1
    assert turn.stop_reason == MODEL_WANTS_TOOLS  # "stop" with tool calls is still tool use


def test_finish_reasons() -> None:
    model, _ = _model(lambda _r: _reply({"role": "assistant", "content": "done"}, "stop"))
    assert model.complete("s", [], [], 10, 1.0).stop_reason == MODEL_DONE
    model, _ = _model(lambda _r: _reply({"role": "assistant", "content": "cut"}, "length"))
    assert model.complete("s", [], [], 10, 1.0).stop_reason == MODEL_TRUNCATED


@pytest.mark.parametrize(("status", "error"), [(429, ProviderUnavailable), (503, ProviderUnavailable),
                                               (500, ProviderUnavailable), (400, ProviderRejected),
                                               (401, ProviderRejected)])  # fmt: skip
def test_status_mapping(status: int, error: type[Exception]) -> None:
    model, _ = _model(lambda _r: httpx.Response(status, json={}))
    with pytest.raises(error):
        model.complete("s", [], [], 10, 1.0)


def test_timeouts_are_unavailable() -> None:
    def boom(_r: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("slow")

    model, _ = _model(boom)
    with pytest.raises(ProviderUnavailable, match="timeout"):
        model.complete("s", [], [], 10, 1.0)


def test_streaming_assembles_tool_calls_and_times_them() -> None:
    chunks = [
        {"choices": [{"delta": {"role": "assistant", "tool_calls": [
            {"index": 0, "id": "c9", "function": {"name": "get_", "arguments": '{"stay'}}]}}]},
        {"choices": [{"delta": {"tool_calls": [{"index": 0, "function": {"name": "stay", "arguments": '_id": "X"}'}}]}}]},  # noqa: E501
        {"choices": [{"delta": {}, "finish_reason": "tool_calls"}]},
        {"choices": [], "usage": {"prompt_tokens": 3, "completion_tokens": 2}},
    ]  # fmt: skip
    body = "".join(f"data: {json.dumps(c)}\n\n" for c in chunks) + "data: [DONE]\n\n"
    model, seen = _model(lambda _r: httpx.Response(200, text=body, headers={"content-type": "text/event-stream"}))
    model.stream = True
    turn = model.complete("s", [], [TOOL], 10, 1.0)
    assert seen[0]["stream"] is True
    assert turn.tool_calls[0].name == "get_stay" and turn.tool_calls[0].arguments == {"stay_id": "X"}
    assert turn.usage.output_tokens == 2 and model.last_timing["ttft_s"] is not None


def test_no_vision() -> None:
    model, _ = _model(lambda _r: httpx.Response(200, json={}))
    with pytest.raises(ProviderRejected, match="no_vision"):
        model.read_image("image/png", b"", 1.0)
