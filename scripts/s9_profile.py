"""Profile Stage 9's stored live results, read-only (M0 metrics audit, M1 root causes).

Reads files from a pinned commit with `git show <ref>:<path>`. It never checks anything out, writes nothing in the
Stage 9 repo, calls no model and costs nothing. Standard library only.

    python scripts/s9_profile.py --repo C:/projects/project1/loyalty-support-modernization --ref 97f6b1f \
        --out results/s9-profile-2026-11-23

Per-turn token counts come from Stage 9's spend ledger. The ledger has no case ID, so turns are matched to cases by
order: runs went one case at a time, so each case's turns are the next ledger rows whose input and output tokens add up
exactly to the case's totals. Any case that doesn't add up exactly is reported, never forced.

Prices: the list prices Stage 9 used (config/ai/hg-demo.yaml, checked 2026-11-06), read from that file.
SYNTHETIC data, simulated engagement.
"""

from __future__ import annotations

import argparse
import hashlib
import itertools
import json
import math
import statistics
import subprocess
import sys
from collections import Counter, defaultdict
from datetime import UTC, datetime
from pathlib import Path

HELDOUT_RUNS = ("c-heldout-r1", "c-heldout-r2", "c-heldout-r3")
OTHER_RUNS = (
    "c-live-dev",
    "c-live-validation",
    "c-stress",
    "c-stress-r2",
    "c-stress-r3",
    "c-fairness",
    "c-heldout-lost",
    "ablation-no-repair",
    "ablation-three-turns",
    "ablation-half-context",
)
ACCEPTED_STOPS = ("sufficient_evidence", "missing_information")
LEDGER = "benchmarks/results/live/spend-ledger.jsonl"
LABELS = "benchmarks/datasets/v1/labels/heldout.jsonl"
AI_CONFIG = "config/ai/hg-demo.yaml"


class Source:
    def __init__(self, repo: str, ref: str) -> None:
        self.repo, self.ref = repo, ref
        self.read: dict[str, str] = {}

    def text(self, path: str) -> str:
        out = subprocess.run(
            ["git", "-C", self.repo, "show", f"{self.ref}:{path}"], capture_output=True, check=True
        ).stdout
        self.read[path] = hashlib.sha256(out).hexdigest()
        return out.decode("utf-8")

    def jsonl(self, path: str) -> list[dict]:
        return [json.loads(line) for line in self.text(path).splitlines() if line.strip()]

    def commit(self) -> str:
        out = subprocess.run(["git", "-C", self.repo, "rev-parse", self.ref], capture_output=True, check=True)
        return out.stdout.decode().strip()


def pct_stage9(values: list[float], p: float) -> float:
    """Stage 9's method (evaluations/decide.py latency_p95): index int(p * n) of the sorted values."""
    ordered = sorted(values)
    return ordered[min(int(p * len(ordered)), len(ordered) - 1)]


def pct_nearest_rank(values: list[float], p: float) -> float:
    """Nearest rank: the ceil(p * n)-th smallest value. Stage 11's stated method."""
    ordered = sorted(values)
    return ordered[max(math.ceil(p * len(ordered)) - 1, 0)]


def summary(values: list[float]) -> dict:
    if not values:
        return {"n": 0}
    return {
        "n": len(values),
        "p50": pct_nearest_rank(values, 0.50),
        "p95_nearest_rank": pct_nearest_rank(values, 0.95),
        "p95_stage9_method": pct_stage9(values, 0.95),
        "p99_nearest_rank": pct_nearest_rank(values, 0.99),
        "max": max(values),
        "mean": round(statistics.fmean(values), 4),
    }


def prices(src: Source) -> tuple[float, float]:
    """The two numbers under claude-haiku-5-5 in Stage 9's AI config, without a YAML dependency."""
    inside, found = False, {}
    for line in src.text(AI_CONFIG).splitlines():
        if line.strip().startswith("claude-haiku-5-5:"):
            inside = True
            continue
        if inside:
            key, _, value = line.strip().partition(":")
            if key in ("input_per_mtok", "output_per_mtok"):
                found[key] = float(value.split("#")[0])
            if len(found) == 2:
                break
    return found["input_per_mtok"], found["output_per_mtok"]


def match_turns(cases: list[dict], turns: list[dict]) -> tuple[list[list[dict]], list[str], int]:
    """Give each case the next ledger rows whose tokens add up exactly to its totals."""
    out, unmatched, i = [], [], 0
    for case in cases:
        want_in, want_out = case["input_tokens"], case["output_tokens"]
        got: list[dict] = []
        sum_in = sum_out = 0
        while i < len(turns) and (sum_in < want_in or (sum_in == want_in and sum_out < want_out)):
            got.append(turns[i])
            sum_in += turns[i]["input_tokens"]
            sum_out += turns[i]["output_tokens"]
            i += 1
        if sum_in != want_in or sum_out != want_out:
            unmatched.append(case["case_id"])
        out.append(got)
    return out, unmatched, len(turns) - i


def linear_fit(xs: list[float], ys: list[float]) -> dict:
    mx, my = statistics.fmean(xs), statistics.fmean(ys)
    sxx = sum((x - mx) ** 2 for x in xs)
    slope = sum((x - mx) * (y - my) for x, y in zip(xs, ys, strict=True)) / sxx if sxx else 0.0
    return {"seconds_per_turn": round(slope, 3), "intercept_s": round(my - slope * mx, 3), "n": len(xs)}


def profile(src: Source) -> dict:
    p_in, p_out = prices(src)
    ledger = src.jsonl(LEDGER)
    by_run: dict[str, list[dict]] = defaultdict(list)
    for row in ledger:
        by_run[row["run"]].append(row)
    labels = {row["case_id"]: row for row in src.jsonl(LABELS)}

    runs = {}
    for name in HELDOUT_RUNS + OTHER_RUNS:
        base = f"benchmarks/results/live/{name}"
        manifest = json.loads(src.text(f"{base}/manifest.json"))
        results = src.jsonl(f"{base}/results.jsonl")
        runs[name] = (manifest, results)

    # ---- cost: two computations of the same thing ----
    cost_check = []
    for name, (manifest, results) in runs.items():
        ledger_total = round(sum(r["cost_usd"] for r in by_run.get(name, [])), 6)
        cost_check.append(
            {
                "run": name,
                "fault": manifest.get("fault"),
                "manifest_total_usd": manifest["total_cost_usd"],
                "results_sum_usd": round(sum(r["cost_usd"] for r in results), 6),
                "ledger_sum_usd": ledger_total,
                "ledger_rows": len(by_run.get(name, [])),
                "cases": len(results),
                "started_or_finished_utc": manifest.get("finished_at_utc"),
            }
        )

    # ---- held-out, the three decision runs pooled ----
    cases, turns_per_case, unmatched_all, leftover = [], [], [], {}
    for name in HELDOUT_RUNS:
        _manifest, results = runs[name]
        grouped, unmatched, left = match_turns(results, by_run[name])
        unmatched_all += [f"{name}:{c}" for c in unmatched]
        leftover[name] = left
        for row, turns in zip(results, grouped, strict=True):
            cases.append(dict(row, run_name=name, turns=len(turns), turn_rows=turns))
            turns_per_case.append(len(turns))

    all_turns = [t for c in cases for t in c["turn_rows"]]
    by_index: dict[int, list[dict]] = defaultdict(list)
    for c in cases:
        for k, t in enumerate(c["turn_rows"], start=1):
            by_index[k].append(t)
    last_turn_out = [c["turn_rows"][-1]["output_tokens"] for c in cases if c["turn_rows"]]

    def turn_cost(t: dict) -> float:
        return (t["input_tokens"] * p_in + t["output_tokens"] * p_out) / 1_000_000

    total_cost = sum(turn_cost(t) for t in all_turns)
    input_cost = sum(t["input_tokens"] * p_in for t in all_turns) / 1_000_000
    turn_index_rows = []
    for k in sorted(by_index):
        rows = by_index[k]
        turn_index_rows.append(
            {
                "turn": k,
                "turns": len(rows),
                "input_p50": pct_nearest_rank([t["input_tokens"] for t in rows], 0.5),
                "output_p50": pct_nearest_rank([t["output_tokens"] for t in rows], 0.5),
                "output_p95": pct_nearest_rank([t["output_tokens"] for t in rows], 0.95),
                "cost_share": round(sum(turn_cost(t) for t in rows) / total_cost, 4),
            }
        )

    # ---- stops and fallbacks ----
    stops = Counter(s for c in cases for s in c["ai_stops"])
    fallback_cases = [c for c in cases if any(s not in ACCEPTED_STOPS for s in c["ai_stops"])]
    fallback_by_case = Counter(c["case_id"] for c in fallback_cases)
    fallback_cost = sum(c["cost_usd"] for c in fallback_cases)

    # ---- by scenario ----
    scen = defaultdict(lambda: {"case_runs": 0, "cost": 0.0, "latency": [], "turns": [], "fallbacks": 0})
    for c in cases:
        key = "+".join(labels[c["case_id"]]["scenarios"])
        row = scen[key]
        row["case_runs"] += 1
        row["cost"] += c["cost_usd"]
        row["latency"].append(c["latency_s"])
        row["turns"].append(c["turns"])
        row["fallbacks"] += int(c in fallback_cases)
    scenario_rows = sorted(
        (
            {
                "scenario": k,
                "case_runs": v["case_runs"],
                "cost_share": round(v["cost"] / sum(x["cost"] for x in scen.values()), 4),
                "cost_per_case_usd": round(v["cost"] / v["case_runs"], 6),
                "latency_p50_s": pct_nearest_rank(v["latency"], 0.5),
                "latency_max_s": max(v["latency"]),
                "turns_mean": round(statistics.fmean(v["turns"]), 2),
                "fallbacks": v["fallbacks"],
            }
            for k, v in scen.items()
        ),
        key=lambda r: -r["cost_share"],
    )

    # ---- latency against turns ----
    single = [c for c in cases if c["ai_runs"] == 1 and c["turns"] > 0]
    latency_by_turns = defaultdict(list)
    for c in single:
        latency_by_turns[c["turns"]].append(c["latency_s"])

    # ---- clock coverage: how many distinct seconds the ledger timestamps hold ----
    stamps = [t["at_utc"] for t in all_turns]
    same_second = sum(1 for a, b in itertools.pairwise(stamps) if a == b)

    return {
        "label": "SYNTHETIC data, simulated engagement. Stage 9 live Claude Haiku 5.5 runs, concurrency 1, "
        "benchmark environment. Observations only.",
        "prices_per_mtok": {"input": p_in, "output": p_out, "source": AI_CONFIG},
        "cost_check": cost_check,
        "ledger_total_usd_all_runs": round(sum(r["cost_usd"] for r in ledger), 6),
        "ledger_rows_all_runs": len(ledger),
        "heldout": {
            "runs": list(HELDOUT_RUNS),
            "case_runs": len(cases),
            "unmatched_cases": unmatched_all,
            "ledger_rows_left_over": leftover,
            "turns_per_case": summary([float(x) for x in turns_per_case]),
            "turns_per_case_counts": dict(sorted(Counter(turns_per_case).items())),
            "ai_runs_per_case": dict(Counter(c["ai_runs"] for c in cases)),
            "input_tokens_per_turn": summary([float(t["input_tokens"]) for t in all_turns]),
            "output_tokens_per_turn": summary([float(t["output_tokens"]) for t in all_turns]),
            "output_tokens_last_turn": summary([float(x) for x in last_turn_out]),
            "input_tokens_per_case": summary([float(c["input_tokens"]) for c in cases]),
            "output_tokens_per_case": summary([float(c["output_tokens"]) for c in cases]),
            "latency_s_worst_investigation": summary([c["latency_s"] for c in cases]),
            "latency_s_by_turns_single_run_cases": {str(k): summary(v) for k, v in sorted(latency_by_turns.items())},
            "latency_vs_turns_fit": linear_fit([float(c["turns"]) for c in single], [c["latency_s"] for c in single]),
            "cost_per_case_usd": summary([c["cost_usd"] for c in cases]),
            "cost_total_usd_from_turns": round(total_cost, 6),
            "cost_share_input": round(input_cost / total_cost, 4),
            "cost_share_output": round(1 - input_cost / total_cost, 4),
            "by_turn_index": turn_index_rows,
            "stops": dict(stops),
            "fallback_case_runs": len(fallback_cases),
            "fallback_cases": dict(fallback_by_case),
            "fallback_cost_usd": round(fallback_cost, 6),
            "fallback_cost_share": round(fallback_cost / sum(c["cost_usd"] for c in cases), 4),
            "by_scenario": scenario_rows,
            "ledger_consecutive_same_second": same_second,
        },
    }


def markdown(p: dict, commit: str) -> str:
    h = p["heldout"]
    lines = [
        "# Stage 9 live results: profile",
        "",
        f"> {p['label']} Commit `{commit}`. Produced by `scripts/s9_profile.py`; raw numbers in `profile.json`.",
        "",
        "## Cost: three records of the same spend",
        "",
        "| Run | Fault | Cases | Ledger rows | Manifest $ | Results sum $ | Ledger sum $ |",
        "|---|---|---|---|---|---|---|",
    ]
    for r in p["cost_check"]:
        lines.append(
            f"| {r['run']} | {r['fault'] or ''} | {r['cases']} | {r['ledger_rows']} | "
            f"{r['manifest_total_usd']:.6f} | {r['results_sum_usd']:.6f} | {r['ledger_sum_usd']:.6f} |"
        )
    lines += [
        "",
        f"Ledger, every live run: {p['ledger_rows_all_runs']} rows, ${p['ledger_total_usd_all_runs']:.6f}.",
        "",
        f"## Held-out decision runs ({', '.join(h['runs'])}), {h['case_runs']} case-runs",
        "",
        f"- Cases whose ledger turns didn't add up exactly: {len(h['unmatched_cases'])} {h['unmatched_cases'] or ''}",
        f"- Ledger rows left over after matching: {h['ledger_rows_left_over']}",
        f"- Model turns per case: {h['turns_per_case']}; counts {h['turns_per_case_counts']}",
        f"- AI runs per case: {h['ai_runs_per_case']}",
        f"- Input tokens per turn: {h['input_tokens_per_turn']}",
        f"- Output tokens per turn: {h['output_tokens_per_turn']}",
        f"- Output tokens, last turn of each case: {h['output_tokens_last_turn']}",
        f"- Worst investigation per case, seconds: {h['latency_s_worst_investigation']}",
        f"- Latency against turns (single-run cases, least squares): {h['latency_vs_turns_fit']}",
        f"- Cost per case, USD: {h['cost_per_case_usd']}",
        f"- Cost share: input {h['cost_share_input']:.1%}, output {h['cost_share_output']:.1%}",
        f"- Stops: {h['stops']}",
        f"- Case-runs with a fallback: {h['fallback_case_runs']} {h['fallback_cases']}; their cost "
        f"${h['fallback_cost_usd']:.6f} ({h['fallback_cost_share']:.1%} of held-out spend)",
        f"- Consecutive ledger rows stamped in the same second: {h['ledger_consecutive_same_second']}",
        "",
        "## By turn index",
        "",
        "| Turn | Turns | Input p50 | Output p50 | Output p95 | Cost share |",
        "|---|---|---|---|---|---|",
    ]
    for r in h["by_turn_index"]:
        lines.append(
            f"| {r['turn']} | {r['turns']} | {r['input_p50']} | {r['output_p50']} | {r['output_p95']} | "
            f"{r['cost_share']:.1%} |"
        )
    lines += [
        "",
        "## Latency by number of turns (single-run cases)",
        "",
        "| Turns | Cases | p50 s | p95 s (nearest rank) | max s |",
        "|---|---|---|---|---|",
    ]
    for k, v in h["latency_s_by_turns_single_run_cases"].items():
        lines.append(f"| {k} | {v['n']} | {v['p50']} | {v['p95_nearest_rank']} | {v['max']} |")
    lines += [
        "",
        "## By scenario (sorted by cost share)",
        "",
        "| Scenario | Case-runs | Cost share | $ per case | Latency p50 s | Latency max s | Turns mean | Fallbacks |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for r in h["by_scenario"]:
        lines.append(
            f"| {r['scenario']} | {r['case_runs']} | {r['cost_share']:.1%} | {r['cost_per_case_usd']:.5f} | "
            f"{r['latency_p50_s']} | {r['latency_max_s']} | {r['turns_mean']} | {r['fallbacks']} |"
        )
    lines += ["", "Every number here comes from Stage 9's stored files at the commit above. Simulated, synthetic."]
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--repo", required=True)
    parser.add_argument("--ref", required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()
    src = Source(args.repo, args.ref)
    commit = src.commit()
    result = profile(src)
    out = Path(args.out)
    if out.exists() and any(out.iterdir()):
        print(f"{out} already has files; results are written once. Use a new folder.", file=sys.stderr)
        return 1
    out.mkdir(parents=True, exist_ok=True)
    (out / "profile.json").write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8")
    (out / "summary.md").write_text(markdown(result, commit), encoding="utf-8")
    manifest = {
        "script": "scripts/s9_profile.py",
        "stage9_commit": commit,
        "files_read_sha256": src.read,
        "written_at_utc": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "cost_usd": 0,
        "label": "SYNTHETIC data, simulated engagement. Read-only analysis of stored results.",
    }
    (out / "manifest.json").write_text(json.dumps(manifest, indent=1) + "\n", encoding="utf-8")
    print(f"wrote {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
