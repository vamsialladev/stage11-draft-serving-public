"""M5's chain (D-022): the order matches arm A's M2 runs, and the $0.60 cap counts arm B's spend only."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

SPEC = importlib.util.spec_from_file_location(
    "m5_chain", Path(__file__).resolve().parents[1] / "scripts" / "m5_chain.py"
)
assert SPEC and SPEC.loader
m5 = importlib.util.module_from_spec(SPEC)
sys.modules["m5_chain"] = m5
SPEC.loader.exec_module(m5)


def test_plan_mirrors_arm_a() -> None:
    ids = [run_id for run_id, _limit, _args in m5.plan()]
    assert ids == [
        *(f"live-b-heldout-r{r}" for r in (1, 2, 3)),
        *(f"live-b-stress-r{r}" for r in (1, 2, 3)),
        *(f"live-b-burst-r{r}" for r in (1, 2, 3)),
        "live-b-group-w1",
        "live-b-group-w2",
    ]
    for _run_id, _limit, args in m5.plan():
        assert "--dataset" in args and args[args.index("--dataset") + 1] == "sealed"
        assert "--arm" not in args  # added once, as "b", when the run starts


def test_cap_counts_only_arm_b() -> None:
    rows = [
        {"run_id": "live-a-heldout-r1", "cost_usd": 0.146433},
        {"run_id": "live-b-heldout-r1", "cost_usd": 0.04},
        {"run_id": "m6x-l40s-s1", "cost_usd": 1.2, "kind": "gpu"},
    ]
    assert m5.arm_b_spent(rows) == 0.04
    assert m5.CAP_USD == 0.60
    assert m5.fits(0.50, 0.10) and not m5.fits(0.51, 0.10)
