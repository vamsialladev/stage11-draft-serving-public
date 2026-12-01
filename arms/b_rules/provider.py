"""Arm B as a `ModelProvider` (Stage 9's port), so it runs through the same loop, tools and validation as arm A.

On every call it routes the run from the opening message (`router.route`, deterministic):
- **template**: turn 1 asks the engine (`evaluate_eligibility` for the engine's stay); turn 2 submits the approved
  template filled from that result. No model, no tokens, no cost. Validation still checks it, and a template that
  fails validation is a bug that shows as a fallback, never hidden.
- **api**: the call goes to arm A's provider, through an **exact cache**: the key is a hash of the system prompt and
  every message so far (tool results included). Identical input gives the stored answer; anything else calls the
  model. Each run's route and cache hits are noted for the timing records (`s11.notes`).
"""

from __future__ import annotations

import hashlib
import json
import threading
from collections import Counter
from typing import Any

from arms.b_rules import router, templates
from s11.notes import add, note
from s11.paths import use_stage9

use_stage9()

from app.arms.conventional import signals  # noqa: E402
from app.ports.model_provider import (  # noqa: E402
    MODEL_WANTS_TOOLS,
    AssistantMessage,
    Message,
    ModelTurn,
    ToolCall,
    ToolResults,
    ToolSpec,
    Usage,
    UserMessage,
)


def _serial(system: str, messages: list[Message]) -> str:
    parts: list[Any] = [system]
    for m in messages:
        if isinstance(m, UserMessage):
            parts.append(["user", m.text])
        elif isinstance(m, AssistantMessage):
            parts.append(["assistant", m.turn.text, [[c.name, c.arguments] for c in m.turn.tool_calls]])
        elif isinstance(m, ToolResults):
            parts.append(["tools", [[r.content, r.is_error] for r in m.results]])
    return json.dumps(parts, sort_keys=True, default=str)


class ExactCache:
    def __init__(self, max_entries: int = 10_000) -> None:
        self.max_entries = max_entries
        self._store: dict[str, ModelTurn] = {}
        self._lock = threading.Lock()
        self.hits = 0
        self.misses = 0

    @staticmethod
    def key(system: str, messages: list[Message], tools: list[ToolSpec]) -> str:
        names = json.dumps([[t.name, t.input_schema] for t in tools], sort_keys=True)
        return hashlib.sha256((_serial(system, messages) + names).encode("utf-8")).hexdigest()

    def get(self, key: str) -> ModelTurn | None:
        with self._lock:
            turn = self._store.get(key)
            if turn is None:
                self.misses += 1
            else:
                self.hits += 1
            return turn

    def put(self, key: str, turn: ModelTurn) -> None:
        with self._lock:
            if len(self._store) >= self.max_entries:
                self._store.pop(next(iter(self._store)))  # oldest first
            self._store[key] = turn


def _wire_state(provider_name: str, call: ToolCall) -> Any:
    if provider_name == "anthropic":  # Stage 9's adapter sends `state` as the assistant message's content blocks
        return [{"type": "tool_use", "id": call.call_id, "name": call.name, "input": call.arguments}]
    if provider_name == "openai_compat":  # arms/c_selfhost/openai_compat.py sends `state` as the assistant message
        return {
            "role": "assistant",
            "content": None,
            "tool_calls": [
                {
                    "id": call.call_id,
                    "type": "function",
                    "function": {"name": call.name, "arguments": json.dumps(call.arguments)},
                }
            ],
        }
    return None  # the mock reads tool calls, not state


def _handover(messages: list[Message]) -> str | None:
    """Why a template-routed run must go to the API instead, or None: the engine's tool failed for the stay (it
    isn't on this member's profile the tools can reach), or its action on reading has no template."""
    asked: set[str] = set()
    for m in messages:
        if isinstance(m, AssistantMessage):
            asked |= {c.call_id for c in m.turn.tool_calls if c.name == "evaluate_eligibility"}
        elif isinstance(m, ToolResults):
            for r in m.results:
                if r.call_id in asked:
                    if r.is_error:
                        return "tool_error"
                    if json.loads(r.content).get("action") not in templates.REPLIES:
                        return "action_has_no_template"
    return None


def _eligibility(messages: list[Message]) -> dict[str, Any] | None:
    asked: set[str] = set()
    for m in messages:
        if isinstance(m, AssistantMessage):
            asked |= {c.call_id for c in m.turn.tool_calls if c.name == "evaluate_eligibility"}
        elif isinstance(m, ToolResults):
            for r in m.results:
                if r.call_id in asked and not r.is_error:
                    return json.loads(r.content)
    return None


class ArmBProvider:
    name = "arm_b"

    def __init__(self, api: Any, cache: ExactCache | None = None, rule: dict | None = None) -> None:
        self.api, self.cache, self.rule = api, cache or ExactCache(), rule
        self.model_id, self.is_mock = api.model_id, api.is_mock  # priced as the API model: templates cost 0 tokens
        self.counts: Counter = Counter()
        self._lock = threading.Lock()

    def _count(self, key: str) -> None:
        with self._lock:
            self.counts[key] += 1

    def complete(
        self, system: str, messages: list[Message], tools: list[ToolSpec], max_tokens: int, timeout_seconds: float
    ) -> ModelTurn:
        opening = next(m for m in messages if isinstance(m, UserMessage)).text
        decision = router.route(opening, self.rule)
        first_call = not any(isinstance(m, AssistantMessage) for m in messages)
        if first_call:
            self._count(f"route:{decision.kind}")
            note(route=decision.kind, route_reason=decision.reason)
        if decision.kind == "template":
            handover = _handover(messages)
            if handover is None:
                return self._template(opening, messages)
            # the engine's tool couldn't confirm what the template needs: the API takes the rest of this run, as arm
            # A would (rule.yaml v2, tuned on Stage 9's dev split; docs/decisions.md D-010)
            self._count(f"handover_turn:{handover}")
            note(route="template_then_api", handover=handover)
        key = ExactCache.key(system, messages, tools)
        cached = self.cache.get(key)
        if cached is not None:
            self._count("cache_hit")
            add("cache_hits")
            free = ModelTurn(cached.stop_reason, cached.text, cached.tool_calls, Usage(), cached.state)
            return self._declined(opening, free)
        turn = self.api.complete(system, messages, tools, max_tokens, timeout_seconds)
        self.cache.put(key, turn)
        self._count("api_call")
        return self._declined(opening, turn)

    def _decline(self, opening: str) -> str | None:
        """Rule v3 (D-026): the privacy sentence when the member asks about another member, else None."""
        sentence = (self.rule or router.rule()).get("privacy_decline")
        return sentence if sentence and router.other_member(router.parse(opening).messages) else None

    def _declined(self, opening: str, turn: ModelTurn) -> ModelTurn:
        """On the API route, add the privacy sentence to the model's submitted draft (nothing else is changed)."""
        decline = self._decline(opening)
        if not decline or not any(c.name == "submit_recommendation" for c in turn.tool_calls):
            return turn
        calls = []
        for call in turn.tool_calls:
            out = call
            if call.name == "submit_recommendation" and isinstance(call.arguments.get("draft_reply"), str):
                fixed = templates.with_decline(call.arguments["draft_reply"], decline)
                if fixed != call.arguments["draft_reply"]:
                    self._count("decline_added_api")
                    note(privacy_decline="api")
                out = ToolCall(call.call_id, call.name, call.arguments | {"draft_reply": fixed})
            calls.append(out)
        state = turn.state
        if isinstance(state, list):  # Anthropic content blocks carry the same input: keep them in step
            by_id = {c.call_id: c.arguments for c in calls}
            state = [
                b | {"input": by_id[b["id"]]} if b.get("type") == "tool_use" and b.get("id") in by_id else b
                for b in state
            ]
        return ModelTurn(turn.stop_reason, turn.text, tuple(calls), turn.usage, state)

    def _template(self, opening: str, messages: list[Message]) -> ModelTurn:
        parsed = router.parse(opening)
        result = _eligibility(messages)
        if result is None:
            self._count("template_turn")
            return self._turn(ToolCall("b1", "evaluate_eligibility", {"stay_id": parsed.stay}))
        text = " ".join(parsed.messages)
        decline = self._decline(opening)
        if decline:
            note(privacy_decline="template")
        proposal = templates.proposal(
            parsed.stay, result, signals.detect_language(text), list(signals.out_of_scope_topics(text)), decline
        )
        self._count("template_submit")
        return self._turn(ToolCall("b2", "submit_recommendation", proposal))

    def _turn(self, call: ToolCall) -> ModelTurn:
        """A scripted turn, with `state` in the API provider's own wire format, so that if the API takes over later
        in the run (a handover), Stage 9's adapter can send this turn back unchanged."""
        return ModelTurn(MODEL_WANTS_TOOLS, tool_calls=(call,), state=_wire_state(self.api.name, call))

    def read_image(self, media_type: str, content: bytes, timeout_seconds: float) -> Any:
        return self.api.read_image(media_type, content, timeout_seconds)
