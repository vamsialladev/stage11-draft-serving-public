"""Seal Stage 11's comparison split (M1.5). Run once; the result is committed before any arm can run on it.

    vendor/stage9/.venv/Scripts/python.exe eval/seal.py            # writes eval/sealed/ (refuses if it exists)
    vendor/stage9/.venv/Scripts/python.exe eval/seal.py --verify   # regenerate in a temp folder, compare hashes

Calls Stage 9's own generator (`seed_data.generator.generate`, pinned clone at 97f6b1f) with a new seed, into a
folder of its own. Stage 9's code is imported, never edited. The seed was declared in docs/plan.md before this ran.

What's kept from the generator's output:
- the held-out and stress splits (cases and labels): the comparison set;
- the documents those cases attach;
- the generator's manifest, which hashes the world (members, stays, ledgers) the cases need. The world itself is
  not committed: it regenerates byte for byte from the seed (`--verify` proves it).
Its dev, validation and fairness splits are thrown away: tuning uses Stage 9's own public dev and validation.

Then a fixed, seeded draw picks the owner's wording sample from the sealed case IDs alone (no outputs exist yet).
SYNTHETIC data, simulated engagement.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import random
import shutil
import sys
import tempfile
from collections import defaultdict
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CLONE = ROOT / "vendor" / "stage9"
SEALED = ROOT / "eval" / "sealed"
SEED = int(os.environ.get("S11_SEALED_SEED", "0"))  # declared in docs/plan.md (M1.5) before generation
WORDING_SEED = 1123
WORDING_PER_ARM = 30
ARMS = ("A", "B", "C1", "C2")
KEEP_SPLITS = ("heldout", "stress")
STAGE9_COMMIT = "97f6b1fc3a973bbe3add90bc29b6a6df9206c4cc"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _generate(out_root: Path) -> None:
    sys.path.insert(0, str(CLONE))
    from seed_data.generator.generate import generate

    generate(SEED, 1.0, out_root, src_root=CLONE, documents=True)


def _case_ids(path: Path) -> list[str]:
    return [json.loads(line)["case_id"] for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def _attached(path: Path) -> set[str]:
    refs = set()
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            for request in json.loads(line).get("requests", []):
                refs |= {a["attachment_id"] for a in request.get("attachments", [])}
    return refs


def wording_sample(heldout_labels: Path) -> dict:
    """30 case IDs per arm, stratified by first scenario, from case IDs and scenarios only. The same 30 cases for
    every arm, so the owner compares like with like; the order shown to the owner is shuffled later, across arms."""
    by_scenario: dict[str, list[str]] = defaultdict(list)
    for line in heldout_labels.read_text(encoding="utf-8").splitlines():
        if line.strip():
            row = json.loads(line)
            by_scenario[row["scenarios"][0]].append(row["case_id"])
    rng = random.Random(WORDING_SEED)
    groups = [sorted(ids) for _key, ids in sorted(by_scenario.items())]
    for ids in groups:
        rng.shuffle(ids)
    picked: list[str] = []
    depth = 0
    while len(picked) < WORDING_PER_ARM:  # round robin across scenarios, so each scenario is represented first
        took = False
        for ids in groups:
            if depth < len(ids) and len(picked) < WORDING_PER_ARM:
                picked.append(ids[depth])
                took = True
        if not took:
            break
        depth += 1
    return {
        "purpose": "Owner's blind wording labels (Stage 9 qa_rubric item member_message). Single labeller, pilot.",
        "seed": WORDING_SEED,
        "per_arm": WORDING_PER_ARM,
        "arms": list(ARMS),
        "case_ids": sorted(picked),
        "rule": (
            "round robin over first scenarios (sorted), each scenario's IDs shuffled with the seed; "
            "same cases for every arm"
        ),
        "chosen_before_outputs": True,
    }


def build(out: Path, work: Path) -> dict:
    _generate(work)
    bench = work / "benchmarks" / "datasets" / "v1"
    (out / "labels").mkdir(parents=True)
    (out / "documents").mkdir()
    for split in KEEP_SPLITS:
        shutil.copyfile(bench / f"{split}.jsonl", out / f"{split}.jsonl")
        shutil.copyfile(bench / "labels" / f"{split}.jsonl", out / "labels" / f"{split}.jsonl")
    generator_manifest = json.loads((bench / "manifest.json").read_text(encoding="utf-8"))
    shutil.copyfile(bench / "manifest.json", out / "generator-manifest.json")
    attached = set().union(*(_attached(out / f"{s}.jsonl") for s in KEEP_SPLITS))
    documents_dir = work / "seed_data" / "v1" / "attachments"
    copied = []
    for doc in sorted(attached):
        for match in sorted(documents_dir.glob(f"{doc}.*")):
            shutil.copyfile(match, out / "documents" / match.name)
            copied.append(match.name)
    truths = [
        line
        for line in (bench / "labels" / "documents.jsonl").read_text(encoding="utf-8").splitlines()
        if line.strip() and json.loads(line)["attachment_id"] in attached
    ]
    (out / "labels" / "documents.jsonl").write_text("".join(t + "\n" for t in truths), encoding="utf-8", newline="\n")
    sample = wording_sample(out / "labels" / "heldout.jsonl")
    (out / "wording_sample.json").write_text(json.dumps(sample, indent=1) + "\n", encoding="utf-8", newline="\n")
    files = {p.relative_to(out).as_posix(): sha256(p) for p in sorted(out.rglob("*")) if p.is_file()}
    return {
        "label": "SYNTHETIC data, simulated engagement. Stage 11 sealed comparison split.",
        "sealed_at_utc": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "seed": SEED,
        "generator": "seed_data.generator (Stage 9)",
        "generator_version": generator_manifest.get("generator_version"),
        "stage9_commit": STAGE9_COMMIT,
        "splits": {s: len(_case_ids(out / f"{s}.jsonl")) for s in KEEP_SPLITS},
        "attached_documents": {"referenced": len(attached), "copied_files": len(copied)},
        "world_hashes_from_generator_manifest": generator_manifest.get("files", {}),
        "files_sha256": files,
        "rules": [
            "No arm is tuned on these cases; config 2 and arm B's routing use Stage 9's dev and validation only.",
            "Arms are frozen (hashes) before the first run on this split.",
            "A measurement bug found after the first run on this split: stop and leave a note for the owner.",
            "Wording sample chosen here, before any output exists.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args()
    if args.verify:
        committed = json.loads((SEALED / "manifest.json").read_text(encoding="utf-8"))
        with tempfile.TemporaryDirectory() as tmp:
            fresh = build(Path(tmp) / "sealed", Path(tmp) / "work")
        diffs = [k for k in ("files_sha256", "world_hashes_from_generator_manifest") if committed[k] != fresh[k]]
        print("verify: identical" if not diffs else f"verify: differs in {diffs}")
        return 0 if not diffs else 1
    if SEALED.exists() and any(SEALED.iterdir()):
        print(f"{SEALED} already exists: a sealed split is written once.", file=sys.stderr)
        return 1
    with tempfile.TemporaryDirectory() as tmp:
        manifest = build(SEALED, Path(tmp) / "work")
    (SEALED / "manifest.json").write_text(json.dumps(manifest, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(
        f"sealed: {manifest['splits']}, documents {manifest['attached_documents']}, "
        f"wording sample {WORDING_PER_ARM} per arm"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
