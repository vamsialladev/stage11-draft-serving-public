"""Serving cost per case: arm A (API) against arm C (one self-hosted GPU), at 2, 20 and 100 properties (D-021).

    vendor/stage9/.venv/Scripts/python.exe scripts/serving_cost_model.py
    vendor/stage9/.venv/Scripts/python.exe scripts/serving_cost_model.py --scenarios
    vendor/stage9/.venv/Scripts/python.exe scripts/serving_cost_model.py --scenarios
        --gpu L4=0.69:live-c2-dev-1:m6-c2-raw-1 --gpu L40S=1.09:live-c2-l40s-dev-1:m6x-c2-l40s-raw-1
    (one command line; split here for width)

Everything it prints is a **projection** from stated inputs. The measured inputs are read from stored results:
arm A's cost per case (the spend ledger rows of its three clean sealed held-out runs) and each GPU's capacity
(a dev run's time to result, and a raw-load run's peak output tokens per second). The assumptions are listed in
`ASSUMPTIONS` and printed with every table. It makes no network call and spends nothing.

How capacity is read, stated so nobody mistakes it for a measurement at scale:
- **sequential**: 3600 / the dev run's mean time to result. One case at a time; a floor.
- **saturated**: the raw load's peak output tokens per second x 3600 / the dev run's mean output tokens per case.
  Ignores prefill and Stage 9's tool time, so it is an upper bound, and latency at that load is far past the target.
"""

from __future__ import annotations

import argparse
import json
import math
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# monthly cases and the busiest hour per fleet size; 2 and 100 come from targets.yaml, 20 is the same per-property rate
FLEETS = {
    2: {"monthly": 320, "busiest_hour": 9},
    20: {"monthly": 3_200, "busiest_hour": 90},
    100: {"monthly": 16_000, "busiest_hour": 450},
}
ASSUMPTIONS = {
    "cases per property per month": "160 (targets.yaml base: 320 for 2 properties, Stage 9 discovery A1)",
    "busiest hour": "9 per hour at 2 properties (targets.yaml: 45 on a peak day x 0.20), scaled with the fleet",
    "always-on GPU": "730 h a month",
    "support-hours GPU": "300 h a month (10 h a day, S11-A1, x 30 days); start and stop not modelled",
    "GPU price": "RunPod Secure Cloud list price per hour, read 2026-11-29; no reserved or volume discount",
    "API price": "arm A's measured cost per case at Claude Haiku 5.5 list prices; no batch or cache discount",
    "excluded": "engineering and on-call time, storage, egress, the gateway; both arms need the gateway",
}
ARM_A_SEALED_RUNS = ("live-a-heldout-r1", "live-a-heldout-r2", "live-a-heldout-r3c-rerun")


@dataclass(frozen=True)
class Gpu:
    name: str
    price_per_h: float
    sequential_per_h: float  # cases per GPU-hour, one at a time
    saturated_per_h: float  # cases per GPU-hour, upper bound


# ---------- pure parts (unit-tested) ----------


def gpus_needed(busiest_hour: float, cases_per_gpu_hour: float) -> int:
    if cases_per_gpu_hour <= 0:
        raise ValueError("capacity must be positive")
    return max(1, math.ceil(busiest_hour / cases_per_gpu_hour))


def gpu_monthly(n_gpus: int, price_per_h: float, hours: float) -> float:
    return n_gpus * price_per_h * hours


def peak_capacity_for_break_even(price_per_h: float, hours: float, api_per_case: float, peak_share: float) -> float:
    """Cases per GPU-hour a GPU must serve at the busiest hour for self-hosting to cost what the API costs.

    At break-even, monthly volume V = n x price x hours / api; the busiest hour is V x peak_share and needs n GPUs, so
    each must handle price x hours x peak_share / api cases an hour, whatever n is.
    """
    return price_per_h * hours * peak_share / api_per_case


def flat_break_even(price_per_h: float, api_per_case: float) -> tuple[float, float]:
    """A queue keeping one always-on GPU busy around the clock: (cases per GPU-hour, cases a month) to match the API."""
    per_hour = price_per_h / api_per_case
    return per_hour, per_hour * 730


def table_rows(gpus: list[Gpu], api_per_case: float, hours: float, capacity: str) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    for props, fleet in FLEETS.items():
        api = fleet["monthly"] * api_per_case
        row: dict[str, object] = {
            "properties": props,
            "cases": fleet["monthly"],
            "api_month": api,
            "api_case": api_per_case,
        }
        for g in gpus:
            per_h = g.sequential_per_h if capacity == "sequential" else g.saturated_per_h
            n = gpus_needed(fleet["busiest_hour"], per_h)
            month = gpu_monthly(n, g.price_per_h, hours)
            row[g.name] = {"gpus": n, "month": month, "case": month / fleet["monthly"], "x_api": month / api}
        rows.append(row)
    return rows


# ---------- reading the stored inputs ----------


def arm_a_cost_per_case() -> tuple[float, int]:
    total, n = 0.0, 0
    for line in (ROOT / "results" / "spend-ledger.jsonl").read_text(encoding="utf-8").splitlines():
        row = json.loads(line) if line.strip() else {}
        if row.get("run_id") in ARM_A_SEALED_RUNS:
            total += float(row["cost_usd"])
    for run in ARM_A_SEALED_RUNS:
        n += int(json.loads((ROOT / "results" / "live" / run / "summary.json").read_text(encoding="utf-8"))["requests"])
    return total / n, n


def gpu_from_runs(name: str, price: float, dev_run: str, raw_run: str) -> Gpu:
    dev = json.loads((ROOT / "results" / "live" / dev_run / "summary.json").read_text(encoding="utf-8"))
    attempts = [
        json.loads(x)
        for x in (ROOT / "results" / "live" / dev_run / "attempts.jsonl").read_text(encoding="utf-8").splitlines()
        if x.strip()
    ]
    live = [a for a in attempts if not a.get("is_mock")]  # follow-up contacts the rules answer never reach the GPU
    cases = {a["dataset_case"] for a in attempts}
    mean_s = sum((a["ended_ms"] - a["started_ms"]) / 1000 for a in live) / len(cases)
    out_per_case = sum(a["output_tokens"] for a in live) / len(cases)
    raw = json.loads((ROOT / "results" / "gpu" / raw_run / "load.json").read_text(encoding="utf-8"))
    peak_tps = max(level["output_tokens_per_s"] for level in raw["levels"])
    assert len(cases) == dev["requests"] > 0, "one summary request per case"
    return Gpu(name, price, 3600 / mean_s, peak_tps * 3600 / out_per_case)


def money(x: float) -> str:
    return f"${x:,.2f}" if x >= 1 else f"${x:.4f}"


def render(gpus: list[Gpu], api_per_case: float, n_api: int, scenarios: bool) -> str:
    out = [
        "Projections, not measurements. Inputs measured: arm A cost per case "
        f"{money(api_per_case)} (mean of {n_api} sealed held-out cases over 3 clean runs, ledger); GPU capacity:"
    ]
    for g in gpus:
        out.append(
            f"- {g.name} at ${g.price_per_h:.2f}/h: sequential {g.sequential_per_h:.0f} cases/GPU-hour, "
            f"saturated (upper bound) {g.saturated_per_h:.0f}"
        )
    plans = [("always-on, sequential capacity", 730, "sequential")]
    if scenarios:
        plans = [
            ("pessimistic: always-on, sequential capacity", 730, "sequential"),
            ("base: support hours only, sequential capacity", 300, "sequential"),
            ("optimistic: support hours only, saturated capacity", 300, "saturated"),
        ]
    for title, hours, capacity in plans:
        out += [
            "",
            f"### {title}",
            "",
            "| Properties | Cases / month | API / month | API / case | "
            + " | ".join(f"{g.name}: GPUs, / month, / case, x API" for g in gpus)
            + " |",
            "|---|---|---|---|" + "---|" * len(gpus),
        ]
        for row in table_rows(gpus, api_per_case, hours, capacity):
            cells = [str(row["properties"]), f"{row['cases']:,}", money(row["api_month"]), money(row["api_case"])]  # type: ignore[arg-type]
            for g in gpus:
                c = row[g.name]
                cells.append(f"{c['gpus']}, {money(c['month'])}, {money(c['case'])}, {c['x_api']:,.0f}x")  # type: ignore[index]
            out.append("| " + " | ".join(cells) + " |")
    peak_share = FLEETS[2]["busiest_hour"] / FLEETS[2]["monthly"]
    out += [
        "",
        "### Where self-hosting would break even",
        "",
        "Interactive traffic sizes the GPUs for the busiest hour, so they idle the rest of the time. A queue "
        "(async or batch) can keep one GPU busy around the clock instead, at the cost of waiting.",
        "",
        "| GPU | Measured cases / GPU-hour (sequential / saturated) | Interactive, always-on: needed at the busiest "
        "hour | Interactive, support hours: needed | Queue, always-on: needed | Queue: monthly cases to break even "
        "|",
        "|---|---|---|---|---|---|",
    ]
    for g in gpus:
        always = peak_capacity_for_break_even(g.price_per_h, 730, api_per_case, peak_share)
        support = peak_capacity_for_break_even(g.price_per_h, 300, api_per_case, peak_share)
        flat_h, flat_month = flat_break_even(g.price_per_h, api_per_case)
        out.append(
            f"| {g.name} | {g.sequential_per_h:.0f} / {g.saturated_per_h:.0f} | {always:,.0f} | "
            f"{support:,.0f} | {flat_h:,.0f} | {flat_month:,.0f} (about {flat_month / 160:,.0f} properties) |"
        )
    out += ["", "Assumptions:"] + [f"- {k}: {v}" for k, v in ASSUMPTIONS.items()]
    return "\n".join(out) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--scenarios", action="store_true", help="pessimistic / base / optimistic")
    parser.add_argument(
        "--gpu", action="append", default=[], help="NAME=PRICE:DEV_RUN:RAW_RUN, read from stored results (repeatable)"
    )
    args = parser.parse_args(argv)
    specs = args.gpu or ["L4=0.69:live-c2-dev-1:m6-c2-raw-1"]
    gpus = []
    for spec in specs:
        name, rest = spec.split("=", 1)
        price, dev_run, raw_run = rest.split(":")
        gpus.append(gpu_from_runs(name, float(price), dev_run, raw_run))
    api, n = arm_a_cost_per_case()
    print(render(gpus, api, n, args.scenarios), end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
