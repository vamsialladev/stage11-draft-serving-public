"""Stage 9's `ModelProvider`, spoken over OpenAI-compatible `/v1/chat/completions` (llama-server, vLLM, the gateway).

- Messages: the system prompt, user text, the assistant turn exactly as the server returned it (kept as `state` and
  sent back unchanged), and one `tool` message per tool result.
- Tools: Stage 9's strict JSON schemas as OpenAI function tools, `tool_choice: auto`.
- Finish reasons map to Stage 9's stops: `tool_calls` -> tool use, `stop` -> done, `length` -> truncated,
  `content_filter` -> refusal. Tool arguments that aren't valid JSON become `{}` and are counted
  (`parse_failures`); the loop's own validation then asks for its one repair, as with any wrong answer.
- Errors: timeouts, connection errors, 429 and 5xx -> `ProviderUnavailable` (the loop's failure count, then the
  rules result); other 4xx -> `ProviderRejected`.
- Streaming (`stream=True`): the same answer, assembled from deltas, plus `last_timing` (TTFT, mean inter-token gap).
- No vision: `read_image` raises `ProviderRejected`, so D22 photos keep the rules path (an arm difference, reported).
"""

from __future__ import annotations

import itertools
import json
import time
from typing import Any

import httpx

from s11.paths import use_stage9

use_stage9()

from app.ports.model_provider import (  # noqa: E402
    MODEL_DONE,
    MODEL_REFUSED,
    MODEL_TRUNCATED,
    MODEL_WANTS_TOOLS,
    AssistantMessage,
    Message,
    ModelTurn,
    ProviderRejected,
    ProviderUnavailable,
    ToolCall,
    ToolResults,
    ToolSpec,
    Usage,
    UserMessage,
)

FINISH = {
    "tool_calls": MODEL_WANTS_TOOLS,
    "stop": MODEL_DONE,
    "length": MODEL_TRUNCATED,
    "content_filter": MODEL_REFUSED,
}


class OpenAICompatibleModel:
    name = "openai_compat"

    def __init__(
        self,
        base_url: str,
        model_id: str,
        *,
        api_key: str = "",
        stream: bool = False,
        is_mock: bool = False,
        client: httpx.Client | None = None,
        extra_body: dict[str, Any] | None = None,
    ) -> None:
        self.base_url, self.model_id, self.stream, self.is_mock = base_url.rstrip("/"), model_id, stream, is_mock
        self._key = api_key
        self.client = client or httpx.Client(trust_env=False)  # one client: building one costs seconds
        self.extra_body = dict(extra_body or {})
        self.parse_failures = 0
        self.last_timing: dict[str, float | None] = {}

    # ---------- wire format ----------

    @staticmethod
    def wire(system: str, messages: list[Message]) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = [{"role": "system", "content": system}]
        for message in messages:
            if isinstance(message, UserMessage):
                out.append({"role": "user", "content": message.text})
            elif isinstance(message, AssistantMessage):
                out.append(message.turn.state)  # the server's own assistant message, unchanged
            elif isinstance(message, ToolResults):
                out += [{"role": "tool", "tool_call_id": r.call_id, "content": r.content} for r in message.results]
        return out

    @staticmethod
    def tools(specs: list[ToolSpec]) -> list[dict[str, Any]]:
        return [
            {
                "type": "function",
                "function": {"name": t.name, "description": t.description, "parameters": t.input_schema},
            }
            for t in specs
        ]

    def _turn(self, message: dict[str, Any], finish: str | None, usage: dict[str, Any]) -> ModelTurn:
        calls = []
        for raw in message.get("tool_calls") or []:
            function = raw.get("function") or {}
            try:
                arguments = json.loads(function.get("arguments") or "{}")
                if not isinstance(arguments, dict):
                    raise ValueError("arguments aren't an object")
            except (json.JSONDecodeError, ValueError):
                self.parse_failures += 1
                arguments = {}
            calls.append(ToolCall(str(raw.get("id") or f"call_{len(calls)}"), str(function.get("name", "")), arguments))
        stop = FINISH.get(finish or "", MODEL_WANTS_TOOLS if calls else MODEL_DONE)
        if calls and stop == MODEL_DONE:
            stop = MODEL_WANTS_TOOLS  # some servers say "stop" while returning tool calls
        state = {"role": "assistant", "content": message.get("content") or None}
        if message.get("tool_calls"):
            state["tool_calls"] = message["tool_calls"]
        return ModelTurn(
            stop_reason=stop,
            text=message.get("content") or "",
            tool_calls=tuple(calls),
            usage=Usage(int(usage.get("prompt_tokens") or 0), int(usage.get("completion_tokens") or 0)),
            state=state,
        )

    # ---------- the port ----------

    def complete(
        self, system: str, messages: list[Message], tools: list[ToolSpec], max_tokens: int, timeout_seconds: float
    ) -> ModelTurn:
        body: dict[str, Any] = {
            "model": self.model_id,
            "messages": self.wire(system, messages),
            "tools": self.tools(tools),
            "tool_choice": "auto",
            "max_tokens": max_tokens,
            **self.extra_body,
        }
        headers = {"X-Request-Deadline-Ms": str(int(timeout_seconds * 1000))}
        if self._key:
            headers["Authorization"] = f"Bearer {self._key}"
        url = f"{self.base_url}/v1/chat/completions"
        try:
            if self.stream:
                return self._complete_stream(url, body, headers, timeout_seconds)
            response = self.client.post(url, json=body, headers=headers, timeout=timeout_seconds)
        except httpx.TimeoutException as exc:
            raise ProviderUnavailable("timeout") from exc
        except httpx.HTTPError as exc:
            raise ProviderUnavailable("unreachable") from exc
        self._raise_for(response.status_code)
        data = response.json()
        choice = (data.get("choices") or [{}])[0]
        self.last_timing = {"ttft_s": None, "itl_s": None}
        return self._turn(choice.get("message") or {}, choice.get("finish_reason"), data.get("usage") or {})

    @staticmethod
    def _raise_for(status: int) -> None:
        if status == 429 or status >= 500:
            raise ProviderUnavailable(f"status_{status}")
        if status >= 400:
            raise ProviderRejected(f"status_{status}")

    def _complete_stream(self, url: str, body: dict[str, Any], headers: dict[str, str], timeout: float) -> ModelTurn:
        body = dict(body, stream=True, stream_options={"include_usage": True})
        started = time.perf_counter()
        first: float | None = None
        stamps: list[float] = []
        content: list[str] = []
        calls: dict[int, dict[str, Any]] = {}
        finish, usage = None, {}
        with self.client.stream("POST", url, json=body, headers=headers, timeout=timeout) as response:
            self._raise_for(response.status_code)
            for line in response.iter_lines():
                if not line.startswith("data: ") or line == "data: [DONE]":
                    continue
                chunk = json.loads(line[6:])
                usage = chunk.get("usage") or usage
                for choice in chunk.get("choices") or []:
                    delta = choice.get("delta") or {}
                    if delta.get("content") or delta.get("tool_calls"):
                        now = time.perf_counter()
                        first = first or now
                        stamps.append(now)
                    if delta.get("content"):
                        content.append(delta["content"])
                    for part in delta.get("tool_calls") or []:
                        empty = {"id": None, "type": "function", "function": {"name": "", "arguments": ""}}
                        slot = calls.setdefault(int(part.get("index", 0)), empty)
                        slot["id"] = part.get("id") or slot["id"]
                        fn = part.get("function") or {}
                        slot["function"]["name"] += fn.get("name") or ""
                        slot["function"]["arguments"] += fn.get("arguments") or ""
                    finish = choice.get("finish_reason") or finish
        gaps = [b - a for a, b in itertools.pairwise(stamps)]
        self.last_timing = {
            "ttft_s": None if first is None else first - started,
            "itl_s": sum(gaps) / len(gaps) if gaps else None,
        }
        message: dict[str, Any] = {"content": "".join(content) or None}
        if calls:
            message["tool_calls"] = [calls[i] for i in sorted(calls)]
        return self._turn(message, finish, usage)

    def read_image(
        self, media_type: str, content: bytes, timeout_seconds: float
    ) -> tuple[dict[str, str | None], Usage]:
        raise ProviderRejected("no_vision")
