"""The Serving Decision Explorer's logic: pure functions from inputs to a `View` of cited lines.

Every number in a `Line` (label, value or note) is one of that line's figures, written by the formatters below.
`tests/test_trace.py` checks it for every input combination, and checks every measured figure against its file.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from explorer.figures import (
    BURST_RUNS,
    COMPARE,
    COST_MODEL,
    DEV_RULE,
    GPU_PRICES,
    GPU_RUNS,
    WAVE_RUNS,
    Figure,
    arm_a_ledger_cost,
    cost_model,
    count_of,
    gpu_capacity,
    latency_target,
    measured,
    read,
    stated,
    summary,
)

OPTIONS = {
    "templates": "Templates + API",
    "api": "API only (Claude Haiku 5.5)",
    "l4": "Self-hosted Qwen3-8B, one L4 GPU",
    "l40s": "Self-hosted Qwen3-8B, one L40S GPU",
}
PATTERNS = {
    "steady": "Steady: one case at a time",
    "burst": "Bursts: a peak-day burst, one worker",
    "wave1": "Busiest hour at 100 properties, one worker",
    "wave2": "Busiest hour at 100 properties, two workers",
}
SCHEDULES = {"support": "Support hours only (10 h a day)", "always": "Around the clock"}
CAPACITIES = {
    "sequential": "Measured: one case at a time",
    "saturated": "Upper bound: the GPU's peak batch throughput",
}
PRESET_PROPERTIES = (2, 20, 100)
ARM = {"api": "a", "templates": "b"}
SELF_HOSTED = ("l4", "l40s")


# ---------- formatting: the only way a number reaches the page ----------


def money(x: float) -> str:
    if x >= 1:
        return f"${x:,.2f}"
    return f"${x:.4f}" if x >= 0.01 else f"${x:.5f}"


def secs(ms: float) -> str:
    s = ms / 1000
    return f"{s:.2f} s" if s < 10 else f"{s:.1f} s"


def pct(ratio: float) -> str:
    v = ratio * 100
    return f"{v:.0f}%" if abs(v - round(v)) < 1e-9 else f"{v:.1f}%"


def count(x: float) -> str:
    return f"{x:,.0f}"


def times(x: float) -> str:
    return f"{x:,.0f}×"


def plain(x: float) -> str:
    return f"{x:g}"


def hourly(x: float) -> str:
    return f"${x:.2f}"


def renderings(fig: Figure) -> set[str]:
    """Every way the formatters can write a figure, as bare numbers (what the trace test compares against)."""
    v = fig.value
    written = {count(v), pct(v), money(v), times(v), plain(v), secs(v), hourly(v)}
    return {w.replace("$", "").replace("%", "").replace("×", "").removesuffix(" s") for w in written}


# ---------- the view ----------


@dataclass(frozen=True)
class Inputs:
    properties: int
    option: str
    pattern: str = "steady"
    schedule: str = "support"
    capacity: str = "sequential"


@dataclass(frozen=True)
class Line:
    label: str
    text: str
    figures: tuple[Figure, ...]
    kind: str  # measured | projection | not measured
    note: str = ""


@dataclass
class View:
    inputs: Inputs
    cost_case: Line
    cost_month: Line
    p50: Line
    p95: Line
    success: Line
    false_approvals: Line
    rule: Line
    rule_pass: bool
    recommendation: Line
    projection_inputs: list[Line] = field(default_factory=list)

    def lines(self) -> list[Line]:
        return [
            self.cost_case,
            self.cost_month,
            self.p50,
            self.p95,
            self.success,
            self.false_approvals,
            self.rule,
            self.recommendation,
            *self.projection_inputs,
        ]


def fleet(properties: int) -> tuple[Figure, Figure]:
    """Cases a month and in the busiest hour: the cost model's FLEETS, scaled per property for other sizes."""
    if properties < 1:
        raise ValueError("at least one property")
    fleets = cost_model().FLEETS
    if properties in fleets:
        f = fleets[properties]
        text = f'{properties}: {{"monthly": {f["monthly"]:_}, "busiest_hour": {f["busiest_hour"]}}}'
        return stated(COST_MODEL, text, f["monthly"]), stated(COST_MODEL, text, f["busiest_hour"])
    base = fleets[2]
    per_month, per_hour = base["monthly"] / 2, base["busiest_hour"] / 2
    return (
        Figure(
            per_month * properties, COST_MODEL, f"FLEETS[2] per property ({per_month:g}) x {properties}", "projection"
        ),
        Figure(
            per_hour * properties, COST_MODEL, f"FLEETS[2] per property ({per_hour:g}) x {properties}", "projection"
        ),
    )


def per_property() -> Figure:
    return stated(COST_MODEL, '"cases per property per month": "160', 160)


def gpu_hours(schedule: str) -> Figure:
    if schedule == "always":
        return stated(COST_MODEL, '"always-on GPU": "730 h a month"', 730)
    return stated(COST_MODEL, '"support-hours GPU": "300 h a month', 300)


def api_cost_per_case(option: str) -> Figure:
    return measured(COMPARE, f"{ARM[option]}.cost_per_case_usd")


def gpu_projection(inputs: Inputs) -> dict[str, Figure]:
    """One self-hosted option's monthly bill and cost per case: the published cost model's own arithmetic."""
    cm = cost_model()
    monthly, busiest = fleet(inputs.properties)
    hours = gpu_hours(inputs.schedule)
    rel, text, value = GPU_PRICES[inputs.option]
    price = stated(rel, text, value)
    sequential, saturated = gpu_capacity(inputs.option)
    capacity = sequential if inputs.capacity == "sequential" else saturated
    gpus = cm.gpus_needed(busiest.value, capacity.value)
    month = cm.gpu_monthly(gpus, price.value, hours.value)
    api = arm_a_ledger_cost()
    _, flat_month = cm.flat_break_even(price.value, api.value)
    p = "projection"
    return {
        "monthly": monthly,
        "busiest": busiest,
        "hours": hours,
        "price": price,
        "capacity": capacity,
        "gpus": Figure(gpus, COST_MODEL, "gpus_needed(busiest hour, cases per GPU-hour)", p),
        "month": Figure(month, COST_MODEL, "gpu_monthly(GPUs, price, hours)", p),
        "case": Figure(month / monthly.value, COST_MODEL, "GPU month / cases a month", p),
        "api_case": api,
        "x_api": Figure(month / (monthly.value * api.value), COST_MODEL, "GPU month / (cases x API per case)", p),
        "break_even": Figure(flat_month / per_property().value, COST_MODEL, "flat_break_even(...) / 160", p),
    }


def _latency(inputs: Inputs, stat: str) -> Line:
    label = "Median draft time (p50)" if stat == "p50" else "Slow-case draft time (p95)"
    if inputs.option in SELF_HOSTED:
        if inputs.pattern != "steady":
            return Line(
                label, "not measured", (), "not measured", "The self-hosted arm was only run one case at a time."
            )
        fig = summary(GPU_RUNS[inputs.option]["dev"], f"vdr_ms_drafts_only.{stat}")
        return Line(label, secs(fig.value), (fig,), "measured", "the dev cases, one at a time (not the sealed split)")
    if inputs.pattern == "steady":
        fig = measured(COMPARE, f"{ARM[inputs.option]}.vdr_ms_drafts_only.{stat}")
        runs = count_of(COMPARE, "pairs")
        return Line(
            label, secs(fig.value), (fig, runs), "measured", f"sealed held-out split, {count(runs.value)} runs pooled"
        )
    if inputs.pattern == "burst":
        figs = tuple(summary(r, f"vdr_ms_drafts_only.{stat}") for r in BURST_RUNS[inputs.option])
        low, high = min(f.value for f in figs), max(f.value for f in figs)
        return Line(
            label,
            f"{secs(low).removesuffix(' s')}–{secs(high)}",
            figs,
            "measured",
            "lowest to highest of the burst runs",
        )
    run = WAVE_RUNS[inputs.pattern][inputs.option]
    fig, requests = summary(run, f"vdr_ms_drafts_only.{stat}"), summary(run, "requests")
    return Line(label, secs(fig.value), (fig, requests), "measured", f"one run, {count(requests.value)} requests")


def _self_hosted(inputs: Inputs, p50: Line, p95: Line, rule: Figure, cases_line: Line) -> View:
    g = gpu_projection(inputs)
    run = GPU_RUNS[inputs.option]["dev"]
    success, cases = summary(run, "quality.case_success"), summary(run, "quality.cases")
    fa = summary(run, "quality.false_approvals")
    rate, drafts, requests = summary(run, "draft_rate"), summary(run, "drafts"), summary(run, "requests")
    passed = rate.value >= rule.value
    props = Figure(inputs.properties, "input", "properties", "assumption")
    gpus = g["gpus"].value
    cost_case = Line(
        "Cost per case",
        money(g["case"].value),
        (g["case"], g["x_api"], g["api_case"]),
        "projection",
        f"{times(g['x_api'].value)} the API alone ({money(g['api_case'].value)})",
    )
    cost_month = Line(
        "Cost per month",
        money(g["month"].value),
        (g["month"], g["gpus"]),
        "projection",
        f"{count(gpus)} GPU{'' if gpus == 1 else 's'}, billed by the hour whether or not cases arrive",
    )
    success_line = Line(
        "Case success",
        f"{count(success.value)}/{count(cases.value)}",
        (success, cases),
        "measured",
        "the dev cases, one run (not the sealed split)",
    )
    fa_line = Line(
        "False approvals",
        count(fa.value),
        (fa,),
        "measured",
        "a credit for a stay the member never claimed (D-019, D-024)",
    )
    rule_line = Line(
        f"Quality rule: drafts on at least {pct(rule.value)} of the dev cases",
        f"{pct(rate.value)} ({count(drafts.value)}/{count(requests.value)}): " + ("pass" if passed else "fail"),
        (rate, drafts, requests, rule),
        "measured",
        "fixed before any result (D-019, D-021)",
    )
    rec = Line(
        "Recommendation",
        f"Not recommended. It failed its pre-registered quality rule ({pct(rate.value)} drafts against "
        f"{pct(rule.value)}) and approved a credit it shouldn't have. Even if it had passed, at "
        f"{count(props.value)} properties it would cost {times(g['x_api'].value)} the API per case "
        f"({money(g['case'].value)} against {money(g['api_case'].value)}, projected). A GPU is paid for by the hour, "
        f"and this workload is small. Self-hosting would only break even with a queue keeping one GPU busy around "
        f"the clock, at about {count(g['break_even'].value)} properties (projection).",
        (rate, rule, props, g["x_api"], g["case"], g["api_case"], g["break_even"]),
        "projection",
    )
    hours_note = SCHEDULES[inputs.schedule]
    hours_figs: tuple[Figure, ...] = (g["hours"],)
    if inputs.schedule == "support":
        hours_figs += (stated(COST_MODEL, "10 h a day", 10),)
    inputs_lines = [
        cases_line,
        Line(
            "Busiest hour",
            f"{plain(g['busiest'].value)} cases",
            (g["busiest"],),
            g["busiest"].kind,
            "GPUs are sized for the busiest hour",
        ),
        Line(
            "GPU price",
            f"{hourly(g['price'].value)} an hour",
            (g["price"],),
            "assumption",
            "RunPod Secure Cloud list price, read 2026-11-29; no discount",
        ),
        Line("GPU hours a month", f"{count(g['hours'].value)} h", hours_figs, "assumption", hours_note),
        Line(
            "Cases per GPU-hour", count(g["capacity"].value), (g["capacity"],), "measured", CAPACITIES[inputs.capacity]
        ),
    ]
    return View(inputs, cost_case, cost_month, p50, p95, success_line, fa_line, rule_line, passed, rec, inputs_lines)


def build(inputs: Inputs) -> View:
    if inputs.option not in OPTIONS or inputs.pattern not in PATTERNS:
        raise ValueError("unknown option or traffic pattern")
    if inputs.schedule not in SCHEDULES or inputs.capacity not in CAPACITIES:
        raise ValueError("unknown GPU schedule or capacity reading")
    p50, p95 = _latency(inputs, "p50"), _latency(inputs, "p95")
    target = latency_target()
    rule = stated(*DEV_RULE)
    monthly, _ = fleet(inputs.properties)
    props = Figure(inputs.properties, "input", "properties", "assumption")
    per_prop = per_property()
    cases_line = Line(
        "Cases a month",
        f"{count(monthly.value)} at {count(props.value)} properties",
        (monthly, props, per_prop),
        monthly.kind,
        f"{count(per_prop.value)} per property (the cost model's base, from Stage 9's discovery)",
    )
    if inputs.option in SELF_HOSTED:
        return _self_hosted(inputs, p50, p95, rule, cases_line)

    arm = ARM[inputs.option]
    other = "templates" if inputs.option == "api" else "api"
    runs = count_of(COMPARE, "pairs")
    n = int(runs.value)
    per_run = tuple(measured(COMPARE, f"pairs.{i}.{arm}_success") for i in range(n))
    cases = measured(COMPARE, "cases")
    fas = tuple(measured(COMPARE, f"pairs.{i}.{arm}_guard.false_approvals") for i in range(n))
    drafts = Figure(
        sum(read(COMPARE)["pairs"][i][f"{arm}_drafts"] for i in range(n)), COMPARE, f"sum of pairs.*.{arm}_drafts"
    )
    requests = measured(COMPARE, f"{arm}.requests")
    rate = Figure(drafts.value / requests.value, COMPARE, f"sum of {arm}_drafts / {arm}.requests")
    passed = rate.value >= rule.value
    per_case, other_case = api_cost_per_case(inputs.option), api_cost_per_case(other)
    month = Figure(monthly.value * per_case.value, COMPARE, "cases a month x cost per case", "projection")

    if len({f.value for f in per_run}) == 1:
        success_text = f"{count(per_run[0].value)}/{count(cases.value)} in each of {count(runs.value)} runs"
    else:
        success_text = ", ".join(count(f.value) for f in per_run) + f" of {count(cases.value)}"
    if len({f.value for f in fas}) == 1:
        fa_text = f"{count(fas[0].value)} in each of {count(runs.value)} runs"
    else:
        fa_text = ", ".join(count(f.value) for f in fas)
    sealed = "the sealed held-out split, the same cases for both"
    cost_case = Line(
        "Cost per case",
        money(per_case.value),
        (per_case,),
        "measured",
        "the sealed held-out runs (spend ledger); the API bills per case, so traffic doesn't change it",
    )
    cost_month = Line(
        "Cost per month",
        money(month.value),
        (month, monthly, per_case),
        "projection",
        f"{count(monthly.value)} cases a month × {money(per_case.value)}",
    )
    success_line = Line("Case success", success_text, (*per_run, cases, runs), "measured", sealed)
    fa_line = Line("False approvals", fa_text, (*fas, runs), "measured", sealed)
    rule_line = Line(
        f"Quality bar: drafts on at least {pct(rule.value)} of cases",
        f"{pct(rate.value)} ({count(drafts.value)}/{count(requests.value)}): " + ("meets it" if passed else "below it"),
        (rate, drafts, requests, rule),
        "measured",
        "the rule was written for the self-hosted arm's dev run (D-021); here it's applied to the sealed split",
    )
    b50, a50 = measured(COMPARE, "b.vdr_ms_drafts_only.p50"), measured(COMPARE, "a.vdr_ms_drafts_only.p50")
    own95 = measured(COMPARE, f"{arm}.vdr_ms_drafts_only.p95")
    if inputs.option == "templates":
        rec = Line(
            "Recommendation",
            f"Recommended (D-025). The same quality as the API alone ({count(per_run[0].value)}/{count(cases.value)}"
            f" in each run, no false approvals) for about a third of the cost: {money(per_case.value)} per case "
            f"against {money(other_case.value)}. Routine requests take an approved template and are ready in about "
            f"a second: median {secs(b50.value)} against {secs(a50.value)}. The slow tail ({secs(own95.value)} at "
            f"p95) still misses the {plain(target.value)} s target; that's the share that goes to the API.",
            (per_run[0], cases, per_case, other_case, b50, a50, own95, target),
            "measured",
        )
    else:
        rec = Line(
            "Recommendation",
            f"Works, but it costs more for the same quality: {money(per_case.value)} per case against "
            f"{money(other_case.value)} with templates + API, and a median wait of {secs(a50.value)} against "
            f"{secs(b50.value)}. Its p95 ({secs(own95.value)}) misses the {plain(target.value)} s target. Keep the "
            f"API for the requests templates can't handle, which is what templates + API does.",
            (per_case, other_case, a50, b50, own95, target),
            "measured",
        )
    return View(inputs, cost_case, cost_month, p50, p95, success_line, fa_line, rule_line, passed, rec, [cases_line])
