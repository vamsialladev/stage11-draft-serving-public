"""Pool M2's arm A runs into one report table (docs/m2-arm-a-report.md quotes it). Reads stored run files only.

    python scripts/m2_report.py --results results/live --out results/live/m2-pooled.json

Flags any request whose handler window overlaps a recorded machine-standby window (`--standby`, UTC ISO pairs from
the Windows System log, Kernel-Power 506/507). Flagged requests stay in the files and are reported both ways:
with them, and without them. Nothing is dropped silently.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from bench.report import CATEGORIES, first_investigations
from s11.stats import summary


def _jsonl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()] if path.exists() else []


def _t(s: str) -> float:
    return datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone(UTC).timestamp()


def run_epoch(manifest: dict, attempts: list[dict], ledger: list[dict]) -> float:
    """The run's start in UTC seconds, from the spend ledger: each paid call is stamped (ms) as it returns, and a
    request's last call returns just before its handler ends (validation and storing take well under a second). The
    ledger rows of the run are matched to the attempts in order, checked by tokens; the median offset is the epoch."""
    rows = [r for r in ledger if r["run_id"] == manifest["run_id"]]
    offsets, i = [], 0
    for a in sorted(attempts, key=lambda a: a["started_ms"]):
        calls = [t for t in a["turns"] if not t["error"]]
        mine, i = rows[i : i + len(calls)], i + len(calls)
        if not calls or len(mine) != len(calls):
            continue
        if [(t["in"], t["out"]) for t in calls] != [(r["input_tokens"], r["output_tokens"]) for r in mine]:
            raise ValueError(f"ledger rows don't match {a['dataset_case']} in {manifest['run_id']}")
        offsets.append(_t(mine[-1]["at_utc"]) - a["ended_ms"] / 1000)
    if not offsets:
        return _t(manifest["finished_at_utc"]) - max((a["ended_ms"] for a in attempts), default=0.0) / 1000
    return sorted(offsets)[len(offsets) // 2]


def run_rows(folder: Path, standby: list[tuple[float, float]], ledger: list[dict]) -> tuple[dict, list[dict]]:
    manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    attempts = _jsonl(folder / "attempts.jsonl")
    rows = first_investigations(manifest, attempts, _jsonl(folder / "requests.jsonl"))
    epoch = run_epoch(manifest, attempts, ledger)
    windows: dict[str, list[tuple[float, float]]] = {}
    for a in attempts:
        windows.setdefault(a["dataset_case"], []).append((a["started_ms"], a["ended_ms"]))
    for r in rows:
        r["standby"] = any(
            epoch + s / 1000 < b and epoch + e / 1000 > a
            for s, e in windows.get(r["dataset_case"], [])
            for a, b in standby
        )
        r["run"] = manifest["run_id"]
    return manifest, rows


def pooled(rows: list[dict]) -> dict[str, Any]:
    answered = [r for r in rows if r.get("answered")]
    drafts = [r for r in answered if r["draft"]]
    return {
        "requests": len(rows),
        "drafts": len(drafts),
        "vdr_ms_drafts_only": summary([r["time_to_result_ms"] for r in drafts]),
        "share_with_draft_within_6s": round(sum(r["time_to_result_ms"] <= 6000 for r in drafts) / len(rows), 4)
        if rows
        else None,
        "breakdown_ms": {c: summary([r["breakdown"][c] for r in answered]) for c in CATEGORIES},
        "model_share_of_handler_p50": round(
            sorted(r["breakdown"]["model"] / max(r["time_to_result_ms"], 1) for r in answered)[len(answered) // 2], 4
        )
        if answered
        else None,
        "turn_e2e_ms": summary([t["e2e_ms"] for r in answered for t in r["turns"] if not t["error"]]),
        "turns_per_request": summary([float(len(r["turns"])) for r in answered]),
        "flagged_standby": sum(1 for r in rows if r.get("standby")),
    }


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--results", type=Path, required=True)
    p.add_argument("--prefix", default="live-a-heldout-r")
    p.add_argument("--standby", nargs="*", default=[], help="START/END UTC ISO pairs, e.g. 2026-11-26T23:19:15Z/...")
    p.add_argument("--out", type=Path)
    p.add_argument("--ledger", type=Path, help="default: <results>/../spend-ledger.jsonl")
    args = p.parse_args(argv)
    standby = [(_t(a), _t(b)) for a, b in (w.split("/") for w in args.standby)]
    ledger = _jsonl(args.ledger or args.results.parent / "spend-ledger.jsonl")
    runs, rows = [], []
    for folder in sorted(args.results.glob(f"{args.prefix}*")):
        if not (folder / "manifest.json").exists():
            continue
        manifest, mine = run_rows(folder, standby, ledger)
        runs.append({"run": manifest["run_id"], "spend_usd": manifest.get("spend_usd"), **pooled(mine)})
        rows += mine
    clean = [r for r in rows if not r.get("standby")]
    out = {
        "label": "SYNTHETIC data, simulated engagement. Arm A live, laptop on home Wi-Fi. Nearest-rank percentiles.",
        "runs": runs,
        "pooled_all": pooled(rows),
        "pooled_without_standby": pooled(clean),
        "standby_windows_utc": args.standby,
        "flagged_requests": [
            {"run": r["run"], "case": r["dataset_case"], "ms": r.get("time_to_result_ms")}
            for r in rows
            if r.get("standby")
        ],
    }
    text = json.dumps(out, indent=1, sort_keys=True)
    if args.out:
        args.out.write_text(text + "\n", encoding="utf-8")
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
