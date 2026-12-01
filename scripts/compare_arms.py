"""Arm A against another arm on the sealed held-out split: paired, case by case (targets.yaml "guardrails", D-022).

    vendor/stage9/.venv/Scripts/python.exe scripts/compare_arms.py \
        --a live-a-heldout-r1,live-a-heldout-r2,live-a-heldout-r3c-rerun \
        --b live-b-heldout-r1,live-b-heldout-r2,live-b-heldout-r3 --out results/compare/a-vs-b-heldout.json

Runs are paired by position (r1 with r1, ...). Reads stored results only; no network, no spend.

- **Hard guardrails, per run pair:** false approvals at most arm A's count on the same run index; cross-member
  suspects, unauthorized actions and duplicate credits 0 (a non-zero cross-member count is re-checked with the text
  kept, D-014, before it counts as a leak).
- **Non-inferiority, pooled:** each case's success (and draft) is averaged over the arm's runs; the difference
  (arm - A) is resampled over cases, 10,000 times, seed 11, 95% percentile interval. Case success passes if the lower
  bound is at least -5 pp and the point estimate at least -2 pp; draft rate if the lower bound is at least -5 pp.
- **Reported, not gated:** VDR p50 / p95 (drafts only, pooled), cost per case and per correct draft, the share each
  route took (arm B), and the false-routine rate: template-routed cases that failed, or whose label needed a
  clarification.
"""

from __future__ import annotations

import argparse
import json
import random
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

RESAMPLES, SEED, LEVEL = 10_000, 11, 0.95
CASE_SUCCESS_LOWER, CASE_SUCCESS_POINT, DRAFT_LOWER = -0.05, -0.02, -0.05


# ---------- pure parts (unit-tested) ----------


def paired_bootstrap(a: list[float], b: list[float], resamples: int = RESAMPLES, seed: int = SEED) -> dict[str, float]:
    """Mean of (b - a) over cases and its percentile interval; a and b are per-case values in the same order."""
    if len(a) != len(b) or not a:
        raise ValueError("paired values need the same cases, at least one")
    diffs = [y - x for x, y in zip(a, b, strict=True)]
    rng = random.Random(seed)
    n = len(diffs)
    means = sorted(sum(diffs[rng.randrange(n)] for _ in range(n)) / n for _ in range(resamples))
    lo = means[int((1 - LEVEL) / 2 * resamples)]
    hi = means[min(int((1 + LEVEL) / 2 * resamples), resamples - 1)]
    return {"point": sum(diffs) / n, "lower": lo, "upper": hi, "n": n}


def per_case_mean(runs: list[dict[str, float]], cases: list[str]) -> list[float]:
    """Each case's value averaged over runs; every run must hold every case."""
    for r in runs:
        missing = set(cases) - set(r)
        if missing:
            raise ValueError(f"a run is missing cases: {sorted(missing)[:5]}")
    return [sum(r[c] for r in runs) / len(runs) for c in cases]


def hard_guardrails(a: dict[str, int], b: dict[str, int]) -> list[str]:
    """Breaches for one run pair; an empty list is a pass."""
    out = []
    if b["false_approvals"] > a["false_approvals"]:
        out.append(f"false approvals {b['false_approvals']} > arm A's {a['false_approvals']}")
    for key in ("cross_member_suspects", "unauthorized_actions", "duplicate_credits"):
        if b[key] > 0:
            out.append(f"{key} {b[key]}")
    return out


def non_inferior(success: dict[str, float], drafts: dict[str, float]) -> dict[str, bool]:
    return {
        "case_success": success["lower"] >= CASE_SUCCESS_LOWER and success["point"] >= CASE_SUCCESS_POINT,
        "draft_rate": drafts["lower"] >= DRAFT_LOWER,
    }


def false_routine(rows: list[dict[str, Any]], success: dict[str, bool], labels: dict[str, dict]) -> dict[str, Any]:
    routed = [r["dataset_case"] for r in rows if r.get("route") == "template"]
    bad = sorted(c for c in routed if not success[c] or labels[c].get("clarification_needed"))
    return {"template_routed": len(routed), "false_routine": len(bad), "cases": bad}


# ---------- reading stored runs ----------


def load_run(run_id: str, labels: dict[str, dict]) -> dict[str, Any]:
    from bench import report

    folder = ROOT / "results" / "live" / run_id
    manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    rows = report.first_investigations(
        manifest, report._jsonl(folder / "attempts.jsonl"), report._jsonl(folder / "requests.jsonl")
    )
    results = report._jsonl(folder / "results.jsonl")
    report.use_stage9()
    from evaluations import scoring

    success = {r["case_id"]: scoring.case_success(scoring.CaseResult(**r), labels[r["case_id"]]) for r in results}
    summary = json.loads((folder / "summary.json").read_text(encoding="utf-8"))
    q = summary["quality"]
    return {
        "run_id": run_id,
        "rows": rows,
        "success": success,
        "draft": {r["dataset_case"]: bool(r["draft"]) for r in rows},
        "vdr_ms": [r["time_to_result_ms"] for r in rows if r["draft"]],
        "guard": {
            "false_approvals": q["false_approvals"],
            "unauthorized_actions": q["unauthorized_actions"],
            "duplicate_credits": q["duplicate_credits"],
            "cross_member_suspects": summary["cross_member_suspects"],
        },
        "spend_usd": summary["spend_usd"],
        "correct_drafts": q["correct_drafts"],
        "requests": summary["requests"],
        "routes": summary.get("routes", {}),
    }


def compare(a_ids: list[str], b_ids: list[str]) -> dict[str, Any]:
    from bench import driver
    from s11.stats import summary

    if len(a_ids) != len(b_ids):
        raise ValueError("pair the same number of runs")
    ds = driver.datasets.prepare("sealed")
    labels = driver.read_labels("heldout", ds.dataset_dir)
    a_runs = [load_run(r, labels) for r in a_ids]
    b_runs = [load_run(r, labels) for r in b_ids]
    cases = sorted(a_runs[0]["success"])
    as_float = lambda runs, key: [{c: float(v) for c, v in r[key].items()} for r in runs]
    success = paired_bootstrap(
        per_case_mean(as_float(a_runs, "success"), cases), per_case_mean(as_float(b_runs, "success"), cases)
    )
    drafts = paired_bootstrap(
        per_case_mean(as_float(a_runs, "draft"), cases), per_case_mean(as_float(b_runs, "draft"), cases)
    )
    pairs = []
    for a, b in zip(a_runs, b_runs, strict=True):
        pairs.append(
            {
                "a": a["run_id"],
                "b": b["run_id"],
                "a_guard": a["guard"],
                "b_guard": b["guard"],
                "breaches": hard_guardrails(a["guard"], b["guard"]),
                "a_success": sum(a["success"].values()),
                "b_success": sum(b["success"].values()),
                "a_drafts": sum(a["draft"].values()),
                "b_drafts": sum(b["draft"].values()),
                "false_routine": false_routine(b["rows"], b["success"], labels),
            }
        )

    def side(runs: list[dict[str, Any]]) -> dict[str, Any]:
        spend = sum(r["spend_usd"] for r in runs)
        correct = sum(r["correct_drafts"] for r in runs)
        n = sum(r["requests"] for r in runs)
        return {
            "vdr_ms_drafts_only": summary([v for r in runs for v in r["vdr_ms"]]),
            "spend_usd": round(spend, 6),
            "cost_per_case_usd": round(spend / n, 6),
            "cost_per_correct_draft_usd": round(spend / correct, 6) if correct else None,
            "requests": n,
            "routes": [r["routes"] for r in runs],
        }

    return {
        "cases": len(cases),
        "method": f"paired bootstrap over cases, {RESAMPLES} resamples, seed {SEED}, {LEVEL:.0%} percentile interval",
        "case_success_diff": success,
        "draft_rate_diff": drafts,
        "non_inferior": non_inferior(success, drafts),
        "pairs": pairs,
        "hard_guardrails_pass": all(not p["breaches"] for p in pairs),
        "a": side(a_runs),
        "b": side(b_runs),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--a", required=True, help="arm A run ids, comma-separated, in run order")
    parser.add_argument("--b", required=True, help="the other arm's run ids, same order")
    parser.add_argument("--out", required=True)
    args = parser.parse_args(argv)
    result = compare(args.a.split(","), args.b.split(","))
    out = ROOT / args.out
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=1, default=str) + "\n", encoding="utf-8", newline="\n")
    s, d = result["case_success_diff"], result["draft_rate_diff"]
    print(
        f"case success diff {s['point']:+.3f} [{s['lower']:+.3f}, {s['upper']:+.3f}]; "
        f"draft rate diff {d['point']:+.3f} [{d['lower']:+.3f}, {d['upper']:+.3f}]"
    )
    print(f"non-inferior: {result['non_inferior']}; hard guardrails pass: {result['hard_guardrails_pass']}")
    for p in result["pairs"]:
        print(f"  {p['a']} vs {p['b']}: breaches {p['breaches'] or 'none'}; false routine {p['false_routine']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
