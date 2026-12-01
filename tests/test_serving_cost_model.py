"""The serving cost model (D-021): arithmetic checked by hand, inputs read from stored results, projections labelled."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

PATH = Path(__file__).resolve().parents[1] / "scripts" / "serving_cost_model.py"
SPEC = importlib.util.spec_from_file_location("serving_cost_model", PATH)
assert SPEC and SPEC.loader
cm = importlib.util.module_from_spec(SPEC)
sys.modules["serving_cost_model"] = cm  # dataclasses look their module up by name
SPEC.loader.exec_module(cm)


def test_gpus_are_sized_for_the_busiest_hour() -> None:
    assert cm.gpus_needed(9, 100) == 1
    assert cm.gpus_needed(450, 100) == 5
    assert cm.gpus_needed(450, 450) == 1
    assert cm.gpus_needed(0, 100) == 1  # a provisioned GPU is paid for even when idle
    with pytest.raises(ValueError):
        cm.gpus_needed(9, 0)


def test_break_even_arithmetic_by_hand() -> None:
    # $1.00/h always-on = $730 a month; at $0.002 a case the API spends that on 365,000 cases; the busiest hour is
    # 9/320 of the month's cases, so 10,265.6 cases an hour, whichever number of GPUs serves them
    assert cm.peak_capacity_for_break_even(1.0, 730, 0.002, 9 / 320) == pytest.approx(10_265.625)
    assert cm.flat_break_even(1.0, 0.002) == pytest.approx((500.0, 365_000.0))


def test_rows_compare_like_with_like() -> None:
    gpu = cm.Gpu("G", 1.0, sequential_per_h=100.0, saturated_per_h=500.0)
    rows = cm.table_rows([gpu], 0.002, 730, "sequential")
    assert [r["properties"] for r in rows] == [2, 20, 100]
    two, hundred = rows[0], rows[2]
    assert two["api_month"] == pytest.approx(0.64)
    assert two["G"] == {"gpus": 1, "month": 730.0, "case": pytest.approx(730 / 320), "x_api": pytest.approx(730 / 0.64)}
    assert hundred["G"]["gpus"] == 5  # 450 at the busiest hour / 100 a GPU-hour
    assert cm.table_rows([gpu], 0.002, 730, "saturated")[2]["G"]["gpus"] == 1


def test_fleet_sizes_match_targets_yaml() -> None:
    text = (PATH.parents[1] / "targets.yaml").read_text(encoding="utf-8")
    assert "monthly_requests: {kind: assumption, value: 320" in text
    assert "monthly_requests: {kind: projected, value: 16000" in text
    assert cm.FLEETS[2] == {"monthly": 320, "busiest_hour": 9}
    assert cm.FLEETS[100] == {"monthly": 16_000, "busiest_hour": 450}
    assert cm.FLEETS[20]["monthly"] / 20 == cm.FLEETS[2]["monthly"] / 2  # the same rate per property


def test_inputs_come_from_stored_results() -> None:
    api, n = cm.arm_a_cost_per_case()
    assert n == 240
    assert api == pytest.approx((0.146433 + 0.139711 + 0.137966) / 240)
    l4 = cm.gpu_from_runs("L4", 0.69, "live-c2-dev-1", "m6-c2-raw-1")
    assert 50 < l4.sequential_per_h < l4.saturated_per_h


def test_every_table_is_labelled_a_projection() -> None:
    gpu = cm.Gpu("G", 1.0, 100.0, 500.0)
    text = cm.render([gpu], 0.002, 240, scenarios=True)
    assert text.startswith("Projections, not measurements.")
    for title in ("pessimistic", "base", "optimistic", "break even", "Assumptions"):
        assert title in text
