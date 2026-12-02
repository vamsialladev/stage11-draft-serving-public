"""Every number the explorer shows starts here: read from a stored result in this repo, with its source.

Simulated engagement, synthetic data. Nothing here calls a model or the network, and nothing reads the sealed split:
the held-out run summaries in `results/` are aggregates that were published with the repo.

A `Figure` is one value and where it came from. `kind` says what it is:
- `measured`: read from a stored run, report or comparison file;
- `assumption`: an input of the published cost model (`scripts/serving_cost_model.py`), with the file that states it;
- `projection`: arithmetic on the two kinds above (built in `model.py`, never read from a file).
"""

from __future__ import annotations

import importlib.util
import json
import re
import sys
from dataclasses import dataclass
from functools import cache
from pathlib import Path
from types import ModuleType
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
COMPARE = "results/compare/a-vs-b-heldout.json"
COST_MODEL = "scripts/serving_cost_model.py"

# Runs behind each serving option and traffic pattern (docs/m5-arm-b-report.md, docs/m6x-faster-gpu-report.md)
BURST_RUNS = {
    "api": ("live-a-burst-r1-rerun", "live-a-burst-r2", "live-a-burst-r3"),
    "templates": ("live-b-burst-r1", "live-b-burst-r2", "live-b-burst-r3"),
}
WAVE_RUNS = {
    "wave1": {"api": "live-a-group-w1", "templates": "live-b-group-w1"},
    "wave2": {"api": "live-a-group-w2", "templates": "live-b-group-w2"},
}
GPU_RUNS = {  # the published cost model's inputs (docs/m6x-faster-gpu-report.md, "Cost model")
    "l4": {"name": "L4", "dev": "live-c2-dev-1", "raw": "m6-c2-raw-1"},
    "l40s": {"name": "L40S", "dev": "live-c2-l40s-dev-1", "raw": "m6x-c2-l40s-raw-2"},
}
GPU_PRICES = {  # RunPod Secure Cloud list price per hour, read 2026-11-29
    "l4": ("docs/m6-arm-c-report.md", "$0.69", 0.69),
    "l40s": ("docs/m6x-faster-gpu-report.md", "$1.09", 1.09),
}
DEV_RULE = ("docs/decisions.md", "rule: draft rate at least 90%", 0.90)  # D-021, the same as M6 (D-019)


@dataclass(frozen=True)
class Figure:
    value: float
    source: str  # repo-relative file
    where: str  # the field (dotted JSON path) or the text that states it
    kind: str = "measured"


@cache
def read(rel: str) -> Any:
    return json.loads((ROOT / rel).read_text(encoding="utf-8"))


def dig(obj: Any, dotted: str) -> Any:
    for part in dotted.split("."):
        obj = obj[int(part)] if isinstance(obj, list) else obj[part]
    return obj


def measured(rel: str, dotted: str) -> Figure:
    return Figure(float(dig(read(rel), dotted)), rel, dotted)


def count_of(rel: str, dotted: str) -> Figure:
    """How many entries a list in a stored file has (for example, the run pairs in a comparison)."""
    return Figure(float(len(dig(read(rel), dotted))), rel, f"{dotted} (count)")


def stated(rel: str, text: str, value: float) -> Figure:
    """An assumption a document states word for word; refuses if the text isn't there."""
    if text not in (ROOT / rel).read_text(encoding="utf-8"):
        raise ValueError(f"{rel} doesn't state {text!r}")
    return Figure(value, rel, text, "assumption")


def summary(run: str, dotted: str) -> Figure:
    return measured(f"results/live/{run}/summary.json", dotted)


@cache
def cost_model() -> ModuleType:
    """The published cost model itself, so the explorer's GPU arithmetic is the one the report used."""
    spec = importlib.util.spec_from_file_location("serving_cost_model", ROOT / COST_MODEL)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules["serving_cost_model"] = module
    spec.loader.exec_module(module)
    return module


def latency_target() -> Figure:
    """targets.yaml `target.value`: the VDR p95 target in seconds (provisional)."""
    text = (ROOT / "targets.yaml").read_text(encoding="utf-8")
    match = re.search(r"^target:\n(?:  .*\n)*?  value: ([0-9.]+)", text, re.M)
    if not match:
        raise ValueError("targets.yaml has no target value")
    return Figure(float(match.group(1)), "targets.yaml", "target.value", "assumption")


def gpu_capacity(key: str) -> tuple[Figure, Figure]:
    """Cases per GPU-hour, sequential (measured floor) and saturated (upper bound), read the cost model's way."""
    run = GPU_RUNS[key]
    gpu = cost_model().gpu_from_runs(run["name"], GPU_PRICES[key][2], run["dev"], run["raw"])
    sources = f"results/live/{run['dev']}/attempts.jsonl + results/gpu/{run['raw']}/load.json"
    return (
        Figure(gpu.sequential_per_h, sources, "3600 / mean time to result (gpu_from_runs)"),
        Figure(gpu.saturated_per_h, sources, "peak output tokens/s x 3600 / output tokens per case (gpu_from_runs)"),
    )


def arm_a_ledger_cost() -> Figure:
    """Arm A's exact cost per case from the spend ledger: the cost model's API input (the comparison file rounds it)."""
    per_case, _ = cost_model().arm_a_cost_per_case()
    return Figure(per_case, "results/spend-ledger.jsonl", "arm A's sealed held-out rows / their requests")
