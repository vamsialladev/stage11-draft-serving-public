"""Arm B: routing from Stage 9's real context builder, templates that pass Stage 9's own validation, the exact cache."""

from __future__ import annotations

import json

import pytest
from app.ai.context import ContextInput, build
from app.ports.model_provider import AssistantMessage, ModelTurn, ToolCall, ToolResult, ToolResults, Usage, UserMessage

from arms.b_rules import router, templates
from arms.b_rules.provider import ArmBProvider, ExactCache


def _opening(action: str = "adjust", stay: str | None = "BR-1001", flags: tuple[str, ...] = (), confirmed: bool = True,
             messages: tuple[str, ...] = ("My points for BR-1001 are missing.",), documents: tuple[str, ...] = ()) -> str:  # fmt: skip  # noqa: E501
    data = ContextInput(messages, action, None, stay, flags, confirmed, "2026-11-02T10:00:00Z", documents=documents)
    return build(data, 8000).text


def test_routine_request_goes_to_a_template() -> None:
    assert router.route(_opening()) == router.Route("template", "routine:adjust")


@pytest.mark.parametrize(
    ("kwargs", "reason"),
    [
        ({"confirmed": False}, "member_not_confirmed"),
        ({"stay": None}, "no_single_stay"),
        ({"action": "request_info"}, "action:request_info"),
        ({"flags": ("posting_in_queue", "non_english")}, "flag:non_english"),
        ({"flags": ("multi_issue",)}, "flag:multi_issue"),
        ({"documents": ("Folio text",)}, "documents"),
        ({"messages": ("first", "second")}, "several_messages"),
    ],
)
def test_anything_unusual_goes_to_the_api(kwargs: dict, reason: str) -> None:
    assert router.route(_opening(**kwargs)) == router.Route("api", reason)


def test_informational_flags_alone_stay_routine() -> None:
    assert router.route(_opening(flags=("posting_in_queue", "duplicate_profiles"))).kind == "template"


def test_template_numbers_come_only_from_the_engine() -> None:
    result = {"action": "deny", "points_owed": 0, "reasons": ["Booked through a channel that earns 0 points", "Not eligible"],  # noqa: E501
              "citations": []}  # fmt: skip
    p = templates.proposal("BR-1001", result, "en", [])
    assert "0 points" not in p["draft_reply"]  # a reason with a number is never quoted
    assert p["draft_reply"].endswith("Not eligible.")
    adjust = templates.proposal("BR-1001", {"action": "adjust", "points_owed": 1250, "reasons": [], "citations": []},
                                "en", [])  # fmt: skip
    assert "1250 points" in adjust["draft_reply"] and adjust["recommended_action"] == "adjust"
    assert set(templates.REPLIES) == set(router.rule()["template_actions"])


def test_templates_pass_stage9_validation() -> None:
    """Stage 9's own `problems_with`, with an evaluated stay and its retrieved citations."""
    from app.ai.tools import Proposal
    from app.ai.validation import problems_with
    from app.domain.eligibility import Eligibility, EligibilityResult, ExistingCredit, NextAction

    citation = {"policy_id": "guest-rewards-earning", "version": 2, "section_id": "s1"}
    for action in templates.REPLIES:
        engine = EligibilityResult("BR-1", Eligibility("eligible") if action == "adjust" else next(iter(Eligibility)),
                                   NextAction(action), None, ExistingCredit.NONE, 1250, 0, 1250 if action == "adjust" else 0,  # noqa: E501
                                   ())  # fmt: skip
        result = {"action": action, "points_owed": engine.points_owed, "reasons": [], "citations": [citation]}
        proposal = Proposal.model_validate(templates.proposal("BR-1", result, "en", []))
        problems = problems_with(proposal, member_stays={"BR-1"}, evaluated={"BR-1": engine},
                                 retrieved={"guest-rewards-earning@2#s1"})  # fmt: skip
        assert problems == [], (action, problems)


def test_cache_key_covers_every_message_and_tool_result() -> None:
    first = [UserMessage("hello")]
    turn = ModelTurn("tool_use", tool_calls=(ToolCall("c1", "get_stay", {"stay_id": None}),))
    a = [*first, AssistantMessage(turn), ToolResults((ToolResult("c1", '{"stays": []}'),))]
    b = [*first, AssistantMessage(turn), ToolResults((ToolResult("c1", '{"stays": ["X"]}'),))]
    assert ExactCache.key("sys", a, []) != ExactCache.key("sys", b, [])
    assert ExactCache.key("sys", a, []) == ExactCache.key("sys", list(a), [])
    assert ExactCache.key("sys", a, []) != ExactCache.key("other system", a, [])


class _Api:
    name, model_id, is_mock = "fake", "fake-model", True

    def __init__(self) -> None:
        self.calls = 0

    def complete(self, *_a: object) -> ModelTurn:
        self.calls += 1
        return ModelTurn("end_turn", text="from the api", usage=Usage(100, 10))

    def read_image(self, *_a: object) -> tuple[dict, Usage]:
        return {}, Usage()


def test_template_path_never_calls_the_api() -> None:
    api = _Api()
    arm = ArmBProvider(api)
    opening = UserMessage(_opening())
    turn1 = arm.complete("sys", [opening], [], 100, 5.0)
    assert [c.name for c in turn1.tool_calls] == ["evaluate_eligibility"] and turn1.usage.input_tokens == 0
    result = {"stay_id": "BR-1001", "action": "adjust", "points_owed": 500, "reasons": [], "citations": []}
    messages = [opening, AssistantMessage(turn1), ToolResults((ToolResult("b1", json.dumps(result)),))]
    turn2 = arm.complete("sys", messages, [], 100, 5.0)
    submitted = turn2.tool_calls[0]
    assert submitted.name == "submit_recommendation" and submitted.arguments["recommended_action"] == "adjust"
    assert api.calls == 0 and arm.counts["route:template"] == 1


def test_api_path_uses_the_exact_cache() -> None:
    api = _Api()
    arm = ArmBProvider(api)
    messages = [UserMessage(_opening(action="request_info"))]
    first = arm.complete("sys", messages, [], 100, 5.0)
    again = arm.complete("sys", list(messages), [], 100, 5.0)
    assert api.calls == 1 and arm.counts["cache_hit"] == 1
    assert again.text == first.text and again.usage.input_tokens == 0  # a hit costs nothing


def test_a_failed_engine_tool_hands_the_run_to_the_api() -> None:
    """Dev cases DV-033, DV-054, VA-023: the tool can't reach the stay. Repeating the call only trips the loop's
    repeat stop; the API takes over and sees the error, as arm A would (rule.yaml v2)."""
    api = _Api()
    arm = ArmBProvider(api)
    opening = UserMessage(_opening(action="deny"))
    turn1 = arm.complete("sys", [opening], [], 100, 5.0)
    failed = ToolResults((ToolResult("b1", '{"error": "not_found"}', is_error=True),))
    turn2 = arm.complete("sys", [opening, AssistantMessage(turn1), failed], [], 100, 5.0)
    assert turn2.text == "from the api" and api.calls == 1
    assert arm.counts["handover_turn:tool_error"] == 1


def test_template_turns_carry_state_the_api_adapter_can_send_back() -> None:
    from arms.b_rules.provider import _wire_state

    call = ToolCall("b1", "evaluate_eligibility", {"stay_id": "BR-1"})
    assert _wire_state("anthropic", call) == [
        {"type": "tool_use", "id": "b1", "name": "evaluate_eligibility", "input": {"stay_id": "BR-1"}}
    ]
    openai = _wire_state("openai_compat", call)
    assert openai["tool_calls"][0]["function"]["arguments"] == '{"stay_id": "BR-1"}'
    assert _wire_state("mock", call) is None
