"""The explorer's calculations: formatters, fleets, the GPU projection against the published report, the choices."""

from __future__ import annotations

import re

import pytest

from explorer import model
from explorer.figures import ROOT, cost_model
from explorer.model import Inputs, build

REPORT = (ROOT / "docs" / "m6x-faster-gpu-report.md").read_text(encoding="utf-8")


@pytest.mark.parametrize(
    ("value", "money", "secs"),
    [(795.7, "$795.70", "795.70 s"), (0.1574, "$0.1574", "0.16 s"), (0.00177, "$0.00177", "0.00 s")],
)
def test_money_and_seconds(value: float, money: str, secs: str) -> None:
    assert model.money(value) == money
    assert model.secs(value * 1000) == secs.replace("795.70", "795.7")


def test_seconds_keep_two_decimals_under_ten() -> None:
    assert model.secs(9947.8) == "9.95 s"
    assert model.secs(1048.1) == "1.05 s"
    assert model.secs(15836.5) == "15.8 s"


def test_percent_drops_a_zero_decimal() -> None:
    assert model.pct(0.9) == "90%"
    assert model.pct(0.85) == "85%"
    assert model.pct(230 / 240) == "95.8%"


@pytest.mark.parametrize("properties", [2, 20, 100])
def test_preset_fleets_are_the_cost_models(properties: int) -> None:
    monthly, busiest = model.fleet(properties)
    assert (monthly.value, busiest.value) == (
        cost_model().FLEETS[properties]["monthly"],
        cost_model().FLEETS[properties]["busiest_hour"],
    )
    assert monthly.kind == "assumption"


def test_a_custom_fleet_scales_the_per_property_rate() -> None:
    monthly, busiest = model.fleet(37)
    assert (monthly.value, busiest.value) == (160 * 37, 4.5 * 37)
    assert monthly.kind == busiest.kind == "projection"
    with pytest.raises(ValueError, match="at least one"):
        model.fleet(0)


@pytest.mark.parametrize(
    ("option", "schedule", "month", "case", "x_api"),
    [
        ("l40s", "always", "$795.70", "$2.49", "1,407×"),  # the report's pessimistic row at 2 properties
        ("l40s", "support", "$327.00", "$1.02", "578×"),  # base and optimistic
    ],
)
def test_gpu_projection_matches_the_published_report(
    option: str, schedule: str, month: str, case: str, x_api: str
) -> None:
    view = build(Inputs(2, option, "steady", schedule, "sequential"))
    assert (view.cost_month.text, view.cost_case.text) == (month, case)
    assert view.cost_case.note.startswith(x_api)
    for written in (month, case, x_api):
        assert written in REPORT


def test_gpu_projection_matches_the_cost_models_own_table() -> None:
    cm = cost_model()
    for option, name in (("l4", "L4"), ("l40s", "L40S")):
        seq, sat = model.gpu_capacity(option)
        gpu = cm.Gpu(name, model.GPU_PRICES[option][2], seq.value, sat.value)
        api = model.arm_a_ledger_cost().value
        for hours, schedule in ((730, "always"), (300, "support")):
            for capacity in ("sequential", "saturated"):
                rows = cm.table_rows([gpu], api, hours, capacity)
                for row in rows:
                    g = model.gpu_projection(Inputs(row["properties"], option, "steady", schedule, capacity))
                    assert g["gpus"].value == row[name]["gpus"]
                    assert g["month"].value == pytest.approx(row[name]["month"])
                    assert g["x_api"].value == pytest.approx(row[name]["x_api"])


def test_break_even_matches_the_cost_models_output() -> None:
    """The report's command (docs/m6x-faster-gpu-report.md), run here; the report itself rounds to 'about 2,800'."""
    cm = cost_model()
    gpus = [
        cm.gpu_from_runs("L4", 0.69, "live-c2-dev-1", "m6-c2-raw-1"),
        cm.gpu_from_runs("L40S", 1.09, "live-c2-l40s-dev-1", "m6x-c2-l40s-raw-2"),
    ]
    api, n = cm.arm_a_cost_per_case()
    printed = cm.render(gpus, api, n, scenarios=True)
    for option in ("l4", "l40s"):
        text = build(Inputs(2, option, "steady", "always")).recommendation.text
        found = re.search(r"about ([\d,]+) properties", text)
        assert found and f"(about {found.group(1)} properties)" in printed
    assert "about 2,800 properties" in REPORT


def test_more_traffic_needs_more_gpus_and_saturated_capacity_needs_fewer() -> None:
    seq = model.gpu_projection(Inputs(100, "l4", "steady", "always", "sequential"))
    sat = model.gpu_projection(Inputs(100, "l4", "steady", "always", "saturated"))
    assert seq["gpus"].value == 5 and sat["gpus"].value == 1
    assert model.gpu_projection(Inputs(500, "l4", "steady", "always"))["gpus"].value > seq["gpus"].value


def test_api_cost_scales_with_volume_and_ignores_traffic() -> None:
    a = build(Inputs(2, "templates", "steady"))
    b = build(Inputs(20, "templates", "burst"))
    assert a.cost_case.text == b.cost_case.text == "$0.00056"
    assert a.cost_month.text == "$0.1792" and b.cost_month.text == "$1.79"


def test_the_choices_and_their_verdicts() -> None:
    templates, api = build(Inputs(2, "templates")), build(Inputs(2, "api"))
    l4, l40s = build(Inputs(2, "l4")), build(Inputs(2, "l40s"))
    assert templates.rule_pass and api.rule_pass
    assert not l4.rule_pass and not l40s.rule_pass
    assert templates.recommendation.text.startswith("Recommended (D-025)")
    assert api.recommendation.text.startswith("Works, but it costs more")
    assert l4.recommendation.text.startswith("Not recommended") and l40s.rule.text == "85% (17/20): fail"
    assert l4.rule.text == "80% (16/20): fail"
    assert templates.success.text == api.success.text == "78/80 in each of 3 runs"
    assert templates.false_approvals.text == "0 in each of 3 runs" and l40s.false_approvals.text == "1"


@pytest.mark.parametrize(
    ("pattern", "p50", "p95"),
    [
        ("steady", "1.05 s", "11.6 s"),
        ("burst", "0.94–1.35 s", "10.0–13.9 s"),
        ("wave1", "1.50 s", "29.0 s"),
        ("wave2", "1.40 s", "12.3 s"),
    ],
)
def test_templates_latency_per_traffic_pattern(pattern: str, p50: str, p95: str) -> None:
    view = build(Inputs(100, "templates", pattern))
    assert (view.p50.text, view.p95.text) == (p50, p95)


def test_self_hosted_latency_is_not_invented_for_unmeasured_patterns() -> None:
    assert build(Inputs(2, "l40s", "steady")).p50.text == "11.5 s"
    for pattern in ("burst", "wave1", "wave2"):
        view = build(Inputs(2, "l40s", pattern))
        assert view.p50.text == view.p95.text == "not measured" and view.p50.figures == ()


def test_unknown_inputs_are_refused() -> None:
    with pytest.raises(ValueError):
        build(Inputs(2, "gpu-cluster"))
    with pytest.raises(ValueError):
        build(Inputs(2, "l4", schedule="weekends"))
