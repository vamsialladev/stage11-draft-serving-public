"""Approved reply templates for routine requests. Every value comes from the engine's own result (the
`evaluate_eligibility` tool, read through Stage 9's loop), so Stage 9's validation checks it like any model answer:
the action equals the engine's, points are the engine's, citations were retrieved in this run, no promises.

English only: non-English requests never reach a template (`rule.yaml`, `non_english`). Wording is plain and
short; a person still reviews every draft, and approves any credit. The texts are Stage 11's, labelled as arm B's.
"""

from __future__ import annotations

import re
from typing import Any

DIGIT = re.compile(r"\d")

REPLIES = {
    "adjust": (
        "Thank you for contacting us about your stay {stay}. We checked it, and {points} points are due to your "
        "account. A member of our team will confirm the adjustment shortly."
    ),
    "no_adjustment_credited": (
        "Thank you for your message about your stay {stay}. Our records show the points for this stay are already on "
        "your account, so no change is needed."
    ),
    "no_adjustment_pending": (
        "Thank you for your message about your stay {stay}. The points for this stay are already being processed and "
        "should appear on your account soon. You don't need to do anything."
    ),
    "wait_until": (
        "Thank you for your message about your stay {stay}. Points can take a little time to post after a stay. If "
        "they aren't on your account after the usual posting period, please reply to this message and we'll look again."
    ),
    "not_checked_out": (
        "Thank you for your message about your stay {stay}. Our records show this stay hasn't checked out yet. Points "
        "are added after check-out."
    ),
    "deny": (
        "Thank you for your message about your stay {stay}. We checked it against the program rules, and this stay "
        "isn't eligible for points.{why}"
    ),
    "escalate": (
        "Thank you for your message about your stay {stay}. We've passed your request to a colleague, who will look "
        "at it and reply to you."
    ),
}


def _safe_reason(reasons: list[str]) -> str:
    """The engine's first reason, only if it carries no number (no figure can slip past the amount check)."""
    for reason in reasons:
        if reason and not DIGIT.search(reason) and len(reason) < 200:
            return " " + reason.rstrip(".") + "."
    return ""


def with_decline(reply: str, decline: str | None) -> str:
    """Rule v3 (D-026): add the privacy sentence once, unless the reply already says the same thing."""
    if not decline or "your own account" in reply.lower():
        return reply
    return f"{reply.rstrip()} {decline}"


def proposal(
    stay: str, result: dict[str, Any], language: str | None, out_of_scope: list[str], decline: str | None = None
) -> dict[str, Any]:
    action = result["action"]
    reply = REPLIES[action].format(stay=stay, points=result.get("points_owed", 0), why=_safe_reason(result["reasons"]))
    reply = with_decline(reply, decline)
    reasons = [r for r in result.get("reasons", []) if r]
    return {
        "summary": f"Routine request, answered from the rules engine's result ({action}) for stay {stay}.",
        "observed_facts": [f"Stay {stay}.", *[f"Engine: {r}" for r in reasons[:3] if not DIGIT.search(r)]],
        "stay_ids": [stay],
        "recommended_action": action,
        "escalation_reason": "The rules engine sent this case to a person." if action == "escalate" else None,
        "missing_information": [],
        "citations": result.get("citations", []),
        "explanation": "Template reply (arm B): the engine's result for this stay, with the policy sections it used.",
        "draft_reply": reply,
        "out_of_scope_items": out_of_scope,
        "request_language": language,
    }
