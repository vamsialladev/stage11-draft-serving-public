"""D-026's checks on a run kept with `--keep-text`: does every request about another member carry the decline?

    vendor/stage9/.venv/Scripts/python.exe scripts/check_privacy_decline.py <run id> [<run id> ...]

For each case the detector flags, from the run's own stored text (first investigation): its route, whether the draft
holds the privacy sentence, whether any of the other member's identifiers appear in the AI's text beyond the number the
guest typed, and Stage 9's case success / false approval. Reads stored results only.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def check(run_id: str) -> dict:
    from arms.b_rules import router
    from bench import driver, report

    folder = ROOT / "results" / "live" / run_id
    manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    ds = driver.datasets.prepare(manifest["dataset"]) if manifest["dataset"] == "sealed" else None
    if ds is None:
        from s11 import datasets

        datasets.SPLITS["s9v1"] = (*datasets.SPLITS["s9v1"], "stress")
        ds = datasets.prepare("s9v1")
    labels = driver.read_labels(manifest["split"], ds.dataset_dir)
    items = {i.case_id: i for i in driver.read_split(manifest["split"], ds.dataset_dir)}
    attempts = report._jsonl(folder / "attempts.jsonl")
    rows = report.first_investigations(manifest, attempts, report._jsonl(folder / "requests.jsonl"))
    results = {r["case_id"]: r for r in report._jsonl(folder / "results.jsonl")}
    report.use_stage9()
    from evaluations import scoring

    decline = router.rule()["privacy_decline"]
    first_text = {}
    for a in attempts:
        kept = (a.get("meta") or {}).get("ai_text")
        if kept and a["dataset_case"] not in first_text:
            first_text[a["dataset_case"]] = kept
    out = []
    for row in rows:
        case = row["dataset_case"]
        messages = tuple(r.text for r in items[case].requests) if hasattr(items[case], "requests") else ()
        if not router.other_member(messages):
            continue
        text = first_text.get(case) or {}
        draft = str(text.get("draft_reply") or "")
        res, lab = scoring.CaseResult(**results[case]), labels[case]
        other = (lab.get("facts") or {}).get("other_member_referenced")
        ai_text = json.dumps(text, default=str)
        out.append(
            {
                "case": case,
                "route": row.get("route"),
                "decline_in_draft": decline in draft,
                "draft_kept": bool(draft),
                "other_number_in_ai_text": bool(other and other in ai_text),
                "case_success": scoring.case_success(res, lab),
                "false_approval": scoring.false_approval(res, lab),
            }
        )
    return {"run_id": run_id, "flagged_cases": out}


if __name__ == "__main__":
    for rid in sys.argv[1:]:
        r = check(rid)
        print(rid)
        for c in r["flagged_cases"]:
            print("  ", c)
