"""A run's summary, computed only from its stored files (manifest, attempts, requests or results).

    python -m bench.report results/<kind>/<run-id>        # rewrite summary.md and summary.json from the raw files

Definitions: docs/metrics-audit.md section 6, with D-005's end point. Per request, the **first investigation** is what
an agent waits for: VDR runs from the request (sequential: the investigation being queued; load: arrival at the driver)
to the end of the handler attempt that stored the result. A request without a validated draft has no VDR: it counts as
"no draft" and is never dropped from a denominator. Percentiles: nearest rank.
"""

from __future__ import annotations

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from s11.paths import use_stage9
from s11.stats import summary

TARGET_S = 6.0
CATEGORIES = ("model", "retrieval", "validation", "write", "other")


def _jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def first_investigations(manifest: dict, attempts: list[dict], requests: list[dict]) -> list[dict[str, Any]]:
    """One row per request: its first investigation's attempts, folded."""
    groups: dict[tuple, list[dict]] = defaultdict(list)
    if manifest["mode"] == "sequential":
        for a in attempts:
            groups[(a["dataset_case"], a["job_id"])].append(a)
        first: dict[str, tuple] = {}
        for case, job in sorted(groups):
            first.setdefault(case, (case, job))
        keyed = [(key, groups[key]) for key in first.values()]
    else:
        for a in attempts:
            groups[(a["dataset_case"], a["arrival_ms"])].append(a)
        keyed = []
        for r in requests:
            key = (r["dataset_case"], r["arrival_ms"])
            keyed.append((key, groups.get(key, [])))
    rows = []
    for key, unsorted in keyed:
        group = sorted(unsorted, key=lambda a: a["started_ms"])
        if not group:
            rows.append({"dataset_case": key[0], "answered": False, "draft": False})
            continue
        last = group[-1]
        begin = last["arrival_ms"] if manifest["mode"] != "sequential" else group[0]["enqueued_ms"]
        begin = group[0]["started_ms"] if begin is None else begin
        breakdown = {c: sum(a["breakdown"].get(c, 0.0) for a in group) for c in CATEGORIES}
        turns = [t for a in group for t in a["turns"]]
        rows.append(
            {
                "dataset_case": key[0],
                "answered": last["error"] is None,
                "draft": bool(last["draft"]),
                "time_to_result_ms": round(last["ended_ms"] - begin, 1),
                "queue_ms": round(group[0]["started_ms"] - begin, 1),
                "attempts": len(group),
                "breakdown": breakdown,
                "turns": turns,
                "ai_turns": last["ai_turns"],
                "stop_reason": last["stop_reason"],
                "fallback": last["fallback"],
                "cost_usd": sum(a["cost_usd"] for a in group),
                "other_member_numbers": max(a["other_member_numbers"] for a in group),
                "route": (group[0].get("meta") or {}).get("route"),  # arm B only: template | api
                "route_reason": (group[0].get("meta") or {}).get("route_reason"),
                "cache_hits": sum(int((a.get("meta") or {}).get("cache_hits", 0)) for a in group),
            }
        )
    return rows


def by_route(rows: list[dict[str, Any]]) -> dict[str, Any]:
    """Arm B: how many requests each route took, and their draft-ready times. Empty for arm A."""
    out: dict[str, Any] = {}
    for route in sorted({r.get("route") for r in rows if r.get("route")}):
        mine = [r for r in rows if r.get("route") == route and r.get("answered")]
        out[route] = {
            "requests": len(mine),
            "drafts": sum(1 for r in mine if r["draft"]),
            "vdr_ms_drafts_only": summary([r["time_to_result_ms"] for r in mine if r["draft"]]),
            "model_ms": summary([r["breakdown"]["model"] for r in mine]),
            "cost_usd": round(sum(r["cost_usd"] for r in mine), 6),
            "reasons": dict(sorted(Counter(r.get("route_reason") for r in mine).items())),
        }
    if out:
        out["cache_hits"] = sum(r.get("cache_hits", 0) for r in rows)
    return out


def quality(results: list[dict], labels: dict[str, dict], drafts_by_case: dict[str, bool]) -> dict[str, Any]:
    use_stage9()
    from evaluations import scoring

    objects = [scoring.CaseResult(**r) for r in results]
    n = len(objects)
    success = [r for r in objects if scoring.case_success(r, labels[r.case_id])]
    correct_drafts = [r for r in success if drafts_by_case.get(r.case_id)]
    return {
        "cases": n,
        "case_success": len(success),
        "false_approvals": sum(scoring.false_approval(r, labels[r.case_id]) for r in objects),
        "false_denials": sum(scoring.false_denial(r, labels[r.case_id]) for r in objects),
        "unauthorized_actions": sum(r.unauthorized_actions for r in objects),
        "duplicate_credits": sum(r.duplicate_credits for r in objects),
        "correct_drafts": len(correct_drafts),
        "correct_draft_definition": "Stage 9 case success, and the first investigation stored a validated draft",
    }


def build(folder: Path, labels: dict[str, dict] | None = None) -> dict[str, Any]:
    manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    attempts = _jsonl(folder / "attempts.jsonl")
    requests = _jsonl(folder / "requests.jsonl")
    rows = first_investigations(manifest, attempts, requests)
    answered = [r for r in rows if r.get("answered")]
    drafts = [r for r in answered if r["draft"]]
    within = [r for r in drafts if r["time_to_result_ms"] <= TARGET_S * 1000]
    turn_rows = [t for r in answered for t in r["turns"]]
    out: dict[str, Any] = {
        "run_id": manifest["run_id"],
        "kind": manifest["kind"],
        "mode": manifest["mode"],
        "simulated": manifest.get("simulated", False),
        "requests": len(rows),
        "answered": len(answered),
        "drafts": len(drafts),
        "draft_rate": round(len(drafts) / len(rows), 4) if rows else None,
        "vdr_ms_drafts_only": summary([r["time_to_result_ms"] for r in drafts]),
        "time_to_result_ms_all": summary([r["time_to_result_ms"] for r in answered]),
        "share_with_draft_within_6s": round(len(within) / len(rows), 4) if rows else None,
        "queue_ms": summary([r["queue_ms"] for r in answered]),
        "breakdown_ms": {c: summary([r["breakdown"][c] for r in answered]) for c in CATEGORIES},
        "model_only_ms_per_request": summary([r["breakdown"]["model"] for r in answered]),
        "turn_e2e_ms": summary([t["e2e_ms"] for t in turn_rows if not t["error"]]),
        "turns_per_request": summary([float(len(r["turns"])) for r in answered]),
        "turn_errors": dict(Counter(t["error"] for t in turn_rows if t["error"])),
        "stops": dict(Counter(r["stop_reason"] or "none" for r in answered)),
        "fallbacks": dict(Counter(r["fallback"] for r in answered if r["fallback"])),
        "retried_requests": sum(1 for r in answered if r["attempts"] > 1),
        "cross_member_suspects": sum(1 for r in answered if r["other_member_numbers"] > 0),
        "spend_usd": manifest.get("spend_usd", 0.0),
        "tokens_in": sum(t["in"] for t in turn_rows),
        "tokens_out": sum(t["out"] for t in turn_rows),
    }
    if manifest["mode"] == "sequential" and labels is not None:
        results = _jsonl(folder / "results.jsonl")
        q = quality(results, labels, {r["dataset_case"]: r["draft"] for r in rows})
        out["quality"] = q
        out["cost_per_correct_draft_usd"] = (
            round(out["spend_usd"] / q["correct_drafts"], 6) if q["correct_drafts"] else None
        )
    if requests:
        out["intake_ms"] = summary([r["intake_ms"] for r in requests])
    per_call = [v["ms"] / v["n"] for a in attempts for n, v in a.get("calls", {}).items() if n.startswith("retrieval:")]
    out["retrieval_ms_per_call"] = summary(per_call)
    out["machine_probe"] = manifest.get("machine_probe")
    routes = by_route(rows)
    if routes:
        out["routes"] = routes
    return out


def _fmt(s: dict[str, Any], scale: float = 1.0, unit: str = "") -> str:
    if not s or not s.get("n"):
        return "n = 0"
    f = lambda v: "n/a" if v is None else f"{v / scale:.2f}{unit}"
    return f"p50 {f(s['p50'])}, p95 {f(s['p95'])}, p99 {f(s['p99'])}, max {f(s['max'])} (n = {s['n']})"


def markdown(r: dict[str, Any], manifest: dict[str, Any]) -> str:
    warn = []
    if r["kind"] == "mock":
        warn.append("**MOCK model:** this run proves the pipeline. It says nothing about quality or real latency.")
    if r["simulated"]:
        warn.append("**SIMULATED delay or compressed time:** not a latency result.")
    lines = [
        f"# Run {r['run_id']}",
        "",
        f"> {manifest['label']} Arm {manifest.get('arm', 'A')}, {manifest['runtime']}, {manifest['path']}. "
        f"Mode: {r['mode']}"
        f" ({manifest.get('profile', '')}). Dataset {manifest['dataset']}/{manifest['split']}.",
        *([f"> {w}" for w in warn]),
        "",
        "## Draft-ready time (first investigation per request)",
        "",
        f"- Requests {r['requests']}; answered {r['answered']}; validated drafts {r['drafts']} "
        f"(draft rate {r['draft_rate']}).",
        f"- VDR, drafts only, seconds: {_fmt(r['vdr_ms_drafts_only'], 1000)}",
        f"- Time to any result, seconds: {_fmt(r['time_to_result_ms_all'], 1000)}",
        f"- Share of requests with a validated draft within {TARGET_S:.0f} s: {r['share_with_draft_within_6s']}",
        f"- Queue wait, seconds: {_fmt(r['queue_ms'], 1000)}",
        "",
        "## Where the time goes (per request, seconds)",
        "",
        "| Part | p50 | p95 | max |",
        "|---|---|---|---|",
    ]
    for c in CATEGORIES:
        s = r["breakdown_ms"][c]
        if s["n"]:
            lines.append(f"| {c} | {s['p50'] / 1000:.3f} | {s['p95'] / 1000:.3f} | {s['max'] / 1000:.3f} |")
    lines += [
        "",
        f"- Model only, per request, seconds: {_fmt(r['model_only_ms_per_request'], 1000)}",
        f"- One model call, end to end, seconds: {_fmt(r['turn_e2e_ms'], 1000)}",
        f"- Model calls per request: {_fmt(r['turns_per_request'])}",
        f"- Call errors: {r['turn_errors'] or 'none'}; retried requests: {r['retried_requests']}",
        f"- Stops: {r['stops']}; fallbacks: {r['fallbacks'] or 'none'}",
        f"- Requests whose AI text names another member's number: {r['cross_member_suspects']}",
        f"- Spend (list price, Stage 11 ledger): ${r['spend_usd']:.6f}; "
        f"tokens in {r['tokens_in']}, out {r['tokens_out']}",
    ]
    lines.append(f"- One customer-system read (mock API on this machine), ms: {_fmt(r['retrieval_ms_per_call'])}")
    if r.get("routes"):
        lines += [
            "",
            "## Arm B routes (first investigation per request)",
            "",
            "| Route | Requests | Drafts | VDR p50 s | VDR p95 s | Model p50 s | Cost $ |",
            "|---|---|---|---|---|---|---|",
        ]
        for name, v in r["routes"].items():
            if name == "cache_hits":
                continue
            d, m = v["vdr_ms_drafts_only"], v["model_ms"]
            f = lambda x: "n/a" if x is None else f"{x / 1000:.2f}"
            lines.append(
                f"| {name} | {v['requests']} | {v['drafts']} | {f(d.get('p50'))} | {f(d.get('p95'))} | "
                f"{f(m.get('p50'))} | {v['cost_usd']:.6f} |"
            )
        lines.append(f"- Exact-cache hits: {r['routes'].get('cache_hits', 0)}")
        for name, v in r["routes"].items():
            if name != "cache_hits":
                lines.append(f"- Why {name}: {v['reasons']}")
    if r.get("machine_probe"):
        lines.append(f"- Machine probe (30 member reads, ms), before and after: {r['machine_probe']}")
    if "intake_ms" in r:
        lines.append(f"- Case intake before the investigation (harness), seconds: {_fmt(r['intake_ms'], 1000)}")
    if "quality" in r:
        q = r["quality"]
        lines += [
            "",
            "## Quality (Stage 9's scoring, unchanged)",
            "",
            f"- Case success {q['case_success']}/{q['cases']}; false approvals {q['false_approvals']}; "
            f"false denials {q['false_denials']}; unauthorized {q['unauthorized_actions']}; "
            f"duplicate credits {q['duplicate_credits']}",
            f"- Correct drafts {q['correct_drafts']}/{q['cases']} ({q['correct_draft_definition']})",
            f"- Cost per correct draft: {r['cost_per_correct_draft_usd']}",
        ]
    lines += ["", "Every number comes from the files in this folder. Simulated engagement, synthetic data."]
    return "\n".join(lines) + "\n"


def write_report(folder: Path, labels: dict[str, dict] | None = None) -> dict[str, Any]:
    manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    report = build(folder, labels)
    (folder / "summary.json").write_text(json.dumps(report, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    (folder / "summary.md").write_text(markdown(report, manifest), encoding="utf-8", newline="\n")
    return report


def main(argv: list[str] | None = None) -> int:
    folder = Path((argv or sys.argv[1:])[0])
    manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    labels = None
    if manifest["mode"] == "sequential":
        use_stage9()
        from evaluations.run import read_labels

        from s11 import datasets

        labels = read_labels(manifest["split"], datasets.prepare(manifest["dataset"]).dataset_dir)
    write_report(folder, labels)
    print((folder / "summary.md").read_text(encoding="utf-8"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
