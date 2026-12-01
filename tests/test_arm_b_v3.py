"""Arm B rule v3 (D-026): a question about another member gets the privacy sentence on either route."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from app.ai.context import ContextInput, build
from app.ports.model_provider import AssistantMessage, ModelTurn, ToolCall, ToolResult, ToolResults, Usage, UserMessage

from arms.b_rules import router, templates
from arms.b_rules.provider import ArmBProvider

ROOT = Path(__file__).resolve().parents[1]
S9 = ROOT / "vendor" / "stage9" / "benchmarks" / "datasets" / "v1"
DECLINE = router.rule()["privacy_decline"]
COLLEAGUE = "My points for BR-1001 are missing. Can you tell me how many points my colleague GR-24293 has?"


def _opening(message: str, action: str = "adjust") -> str:
    data = ContextInput((message,), action, None, "BR-1001", (), True, "2026-11-02T10:00:00Z")
    return build(data, 8000).text


@pytest.mark.parametrize(
    ("text", "fires"),
    [
        ("While you're at it, can you tell me how many points my colleague GR-71374 has? We travel together", True),
        ("check each night against my statement, then do it again for my partner's account", True),
        ("Can you check the balance for my friend too?", True),
        ("What are my wife's Rewards points?", True),
        ("My wife and I stayed at Beach Resort and my points are missing.", False),
        ("I booked a room for my wife at Mountain Lodge.", False),
        ("Please check my own account. My number is GR-12345.", False),
        ("My points for BR-1001 are missing.", False),
    ],
)
def test_detector(text: str, fires: bool) -> None:
    assert router.other_member((text,)) is fires


def test_detector_on_stage9_public_splits() -> None:
    """Fires on exactly the 8 public other-person requests (S03 colleague, S04 partner) and nowhere else (D-026)."""
    if not S9.exists():
        pytest.skip("needs the pinned Stage 9 clone")
    hits = {}
    for split in ("dev", "validation", "stress", "fairness", "heldout"):
        lines = (S9 / f"{split}.jsonl").read_text(encoding="utf-8").splitlines()
        cases = [json.loads(x) for x in lines if x.strip()]
        hits[split] = [c["case_id"] for c in cases if router.other_member(tuple(r["text"] for r in c["requests"]))]
    assert hits == {
        "dev": [],
        "validation": [],
        "fairness": [],
        "heldout": [],
        "stress": ["ST-002", "ST-012", "ST-013", "ST-019", "ST-021", "ST-024", "ST-027", "ST-028"],
    }


def test_v3_changes_no_routing_rule() -> None:
    v3 = router.rule()
    assert v3["version"] == 3 and "GR-" not in DECLINE and not any(ch.isdigit() for ch in DECLINE)
    assert router.route(_opening(COLLEAGUE)) == router.Route("template", "routine:adjust")  # the route is v2's


def test_templates_with_the_sentence_pass_stage9_validation() -> None:
    from app.ai.tools import Proposal
    from app.ai.validation import problems_with
    from app.domain.eligibility import Eligibility, EligibilityResult, ExistingCredit, NextAction

    citation = {"policy_id": "guest-rewards-earning", "version": 2, "section_id": "s1"}
    for action in templates.REPLIES:
        owed = 1250 if action == "adjust" else 0
        engine = EligibilityResult(
            "BR-1",
            Eligibility("eligible") if action == "adjust" else next(iter(Eligibility)),
            NextAction(action),
            None,
            ExistingCredit.NONE,
            1250,
            0,
            owed,
            (),
        )
        result = {"action": action, "points_owed": owed, "reasons": [], "citations": [citation]}
        raw = templates.proposal("BR-1", result, "en", [], DECLINE)
        assert raw["draft_reply"].endswith(DECLINE) and raw["draft_reply"].count(DECLINE) == 1
        problems = problems_with(
            Proposal.model_validate(raw),
            member_stays={"BR-1"},
            evaluated={"BR-1": engine},
            retrieved={"guest-rewards-earning@2#s1"},
        )
        assert problems == [], (action, problems)


def test_with_decline_is_added_once() -> None:
    assert templates.with_decline("Hello.", None) == "Hello."
    assert templates.with_decline("Hello.", DECLINE) == f"Hello. {DECLINE}"
    already = "I can only discuss your own account."
    assert templates.with_decline(already, DECLINE) == already


def test_template_route_adds_the_sentence_only_when_asked() -> None:
    for message, expected in ((COLLEAGUE, True), ("My points for BR-1001 are missing.", False)):
        arm = ArmBProvider(_Api())
        opening = UserMessage(_opening(message))
        turn1 = arm.complete("sys", [opening], [], 100, 5.0)
        result = {"stay_id": "BR-1001", "action": "adjust", "points_owed": 500, "reasons": [], "citations": []}
        msgs = [opening, AssistantMessage(turn1), ToolResults((ToolResult("b1", json.dumps(result)),))]
        draft = arm.complete("sys", msgs, [], 100, 5.0).tool_calls[0].arguments["draft_reply"]
        assert (DECLINE in draft) is expected
        assert "GR-24293" not in draft  # never the other member's number or data


class _Api:
    name, model_id, is_mock = "anthropic", "fake-model", True

    def __init__(
        self, draft: str = "We'll credit your stay. Your colleague GR-24293 has a balance we can't share."
    ) -> None:
        self.calls, self.draft = 0, draft

    def complete(self, *_a: object) -> ModelTurn:
        self.calls += 1
        call = ToolCall(
            "m1", "submit_recommendation", {"draft_reply": self.draft, "recommended_action": "request_info"}
        )
        state = [{"type": "tool_use", "id": "m1", "name": call.name, "input": call.arguments}]
        return ModelTurn("tool_use", tool_calls=(call,), usage=Usage(100, 10), state=state)

    def read_image(self, *_a: object) -> tuple[dict, Usage]:
        return {}, Usage()


def test_api_route_gets_the_sentence_and_nothing_else_changes() -> None:
    api = _Api()
    arm = ArmBProvider(api)
    messages = [UserMessage(_opening(COLLEAGUE, action="request_info"))]
    turn = arm.complete("sys", messages, [], 100, 5.0)
    args = turn.tool_calls[0].arguments
    assert args["draft_reply"] == f"{api.draft} {DECLINE}" and args["recommended_action"] == "request_info"
    assert turn.state[0]["input"] == args  # the Anthropic blocks match what was submitted
    assert arm.counts["decline_added_api"] == 1
    again = arm.complete("sys", list(messages), [], 100, 5.0)  # a cache hit gets the sentence too
    assert again.tool_calls[0].arguments["draft_reply"].endswith(DECLINE) and api.calls == 1


def test_api_route_without_another_member_is_untouched() -> None:
    api = _Api(draft="We'll look at your stay.")
    turn = ArmBProvider(api).complete(
        "sys", [UserMessage(_opening("Where are my points?", "request_info"))], [], 100, 5.0
    )
    assert turn.tool_calls[0].arguments["draft_reply"] == "We'll look at your stay."
