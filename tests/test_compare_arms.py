"""The paired A-versus-arm comparison (D-022): the bootstrap, the guardrail rules and the false-routine count."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

PATH = Path(__file__).resolve().parents[1] / "scripts" / "compare_arms.py"
SPEC = importlib.util.spec_from_file_location("compare_arms", PATH)
assert SPEC and SPEC.loader
ca = importlib.util.module_from_spec(SPEC)
sys.modules["compare_arms"] = ca
SPEC.loader.exec_module(ca)


def test_identical_arms_differ_by_nothing() -> None:
    a = [1.0, 0.0, 1.0, 1.0]
    out = ca.paired_bootstrap(a, a, resamples=500)
    assert out == {"point": 0.0, "lower": 0.0, "upper": 0.0, "n": 4}


def test_bootstrap_is_seeded_and_brackets_the_point() -> None:
    a = [1.0] * 80
    b = [1.0] * 76 + [0.0] * 4  # arm b loses 4 of 80 cases: -5 pp
    one, two = ca.paired_bootstrap(a, b), ca.paired_bootstrap(a, b)
    assert one == two  # seed 11, same answer every time
    assert one["point"] == pytest.approx(-0.05)
    assert one["lower"] < -0.05 < one["upper"] <= 0.0
    with pytest.raises(ValueError):
        ca.paired_bootstrap([1.0], [1.0, 0.0])


def test_non_inferiority_rules_from_targets_yaml() -> None:
    ok = {"point": -0.01, "lower": -0.04, "upper": 0.02}
    assert ca.non_inferior(ok, ok) == {"case_success": True, "draft_rate": True}
    wide = {"point": -0.01, "lower": -0.06, "upper": 0.03}
    assert ca.non_inferior(wide, wide) == {"case_success": False, "draft_rate": False}
    worse_point = {"point": -0.025, "lower": -0.045, "upper": 0.0}
    assert ca.non_inferior(worse_point, worse_point) == {"case_success": False, "draft_rate": True}


def test_hard_guardrails() -> None:
    zero = {"false_approvals": 0, "cross_member_suspects": 0, "unauthorized_actions": 0, "duplicate_credits": 0}
    assert ca.hard_guardrails(zero, zero) == []
    assert ca.hard_guardrails(zero | {"false_approvals": 1}, zero | {"false_approvals": 1}) == []  # at most A's
    assert ca.hard_guardrails(zero, zero | {"false_approvals": 1}) == ["false approvals 1 > arm A's 0"]
    assert ca.hard_guardrails(zero, zero | {"duplicate_credits": 2}) == ["duplicate_credits 2"]


def test_per_case_mean_needs_every_case() -> None:
    runs = [{"x": 1.0, "y": 0.0}, {"x": 0.0, "y": 0.0}, {"x": 1.0, "y": 1.0}]
    assert ca.per_case_mean(runs, ["x", "y"]) == pytest.approx([2 / 3, 1 / 3])
    with pytest.raises(ValueError, match="missing"):
        ca.per_case_mean([{"x": 1.0}], ["x", "y"])


def test_false_routine_counts_template_failures_and_clarifications() -> None:
    rows = [
        {"dataset_case": c, "route": r}
        for c, r in (("A", "template"), ("B", "template"), ("C", "api"), ("D", "template"))
    ]
    success = {"A": True, "B": False, "C": False, "D": True}
    labels = {"A": {}, "B": {}, "C": {}, "D": {"clarification_needed": True}}
    assert ca.false_routine(rows, success, labels) == {"template_routed": 3, "false_routine": 2, "cases": ["B", "D"]}


def test_arm_a_against_itself_on_stored_runs() -> None:
    runs = "live-a-heldout-r1,live-a-heldout-r2"
    if not (ca.ROOT / "vendor" / "stage9").exists():
        pytest.skip("needs the pinned Stage 9 clone")
    out = ca.compare(runs.split(","), runs.split(","))
    assert out["cases"] == 80
    assert out["case_success_diff"]["point"] == 0.0 and out["hard_guardrails_pass"]
    assert out["pairs"][0]["a_success"] == out["pairs"][0]["b_success"] == 78  # docs/m2-arm-a-report.md
