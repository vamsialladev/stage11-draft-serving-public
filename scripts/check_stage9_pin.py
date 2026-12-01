"""Check the pinned Stage 9 clone against Stage 9's own freeze file (M1.5).

    python -I scripts/check_stage9_pin.py                 # vendor/stage9, its benchmarks/configs/freeze.yaml
    python -I scripts/check_stage9_pin.py --json out.json

Hashes the same way Stage 9 does (`evaluations/freeze.py`: SHA-256 with CRLF turned into LF), so a file hashes the
same on Windows and Linux. Reads only. Exit 0 when the files that make up the AI step all match the freeze; exit 1
otherwise. Files outside the AI step that changed after the freeze are listed, not hidden.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CLONE = ROOT / "vendor" / "stage9"
PINNED = "97f6b1fc3a973bbe3add90bc29b6a6df9206c4cc"

# What decides the draft step's behaviour. These must match the freeze for arm A to be "Stage 9's arm C, as is".
AI_STEP = (
    "app/ai/",
    "app/adapters/anthropic_model.py",
    "app/adapters/mock_model.py",
    "app/ports/model_provider.py",
    "app/domain/",
    "app/arms/conventional/",
    "config/ai/",
    "config/prompts/",
    "config/conventional/",
    "policies/",
    "evaluations/journey.py",
    "evaluations/live_model.py",
    "evaluations/member.py",
    "evaluations/world.py",
)


def sha256_lf(path: Path) -> str:
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def frozen(clone: Path) -> dict[str, str]:
    """`files:` entries of freeze.yaml, read without a YAML dependency (two fixed line shapes)."""
    entries, path = {}, None
    for line in (clone / "benchmarks/configs/freeze.yaml").read_text(encoding="utf-8").splitlines():
        if line.startswith("- path: "):
            path = line[len("- path: ") :].strip()
        elif line.startswith("  sha256: ") and path:
            entries[path] = line[len("  sha256: ") :].strip()
            path = None
    return entries


def in_ai_step(path: str) -> bool:
    return any(path == p or (p.endswith("/") and path.startswith(p)) for p in AI_STEP)


PIN_FILE = ROOT / "eval" / "stage9-pin.json"
# Files that changed after Stage 9's freeze and decide the AI step. Each was read and judged in docs/decisions.md D-001.
REVIEWED = {
    "app/ai/config.py": "adds an optional retires_on field to the price; no price or limit changed",
    "app/ai/harness.py": "retirement-date check; AI_PROMPT override (default stays arm_c_v1); tracing wrapper with no "
    "content; loop, limits, budget unchanged",
    "config/ai/hg-demo.yaml": "adds retires_on: null; prices and limits unchanged",
}


def pin_hashes(clone: Path) -> dict[str, str]:
    """Every freeze-listed file plus every file under the AI step, as they are at the pin."""
    paths = set(frozen(clone))
    for prefix in AI_STEP:
        target = clone / prefix
        if target.is_dir():
            paths |= {
                p.relative_to(clone).as_posix()
                for p in target.rglob("*")
                if p.is_file() and "__pycache__" not in p.parts
            }
        elif target.is_file():
            paths.add(prefix)
    return {p: sha256_lf(clone / p) for p in sorted(paths) if (clone / p).exists()}


def check(clone: Path) -> dict:
    head = subprocess.run(["git", "-C", str(clone), "rev-parse", "HEAD"], capture_output=True, text=True, check=True)
    dirty = subprocess.run(
        ["git", "-C", str(clone), "status", "--porcelain"], capture_output=True, text=True, check=False
    )
    rows = {"changed": [], "missing": [], "same": 0}
    for path, want in sorted(frozen(clone).items()):
        file = clone / path
        if not file.exists():
            rows["missing"].append(path)
        elif sha256_lf(file) != want:
            rows["changed"].append(path)
        else:
            rows["same"] += 1
    ai_changed = [p for p in rows["changed"] + rows["missing"] if in_ai_step(p)]
    ai_breaks = [p for p in ai_changed if p not in REVIEWED]
    pin_drift: list[str] = []
    if PIN_FILE.exists():
        pinned = json.loads(PIN_FILE.read_text(encoding="utf-8"))["files_sha256_lf"]
        now = pin_hashes(clone)
        pin_drift = sorted(p for p in set(pinned) | set(now) if pinned.get(p) != now.get(p))
    else:
        pin_drift = ["eval/stage9-pin.json is missing: run with --write-pin once"]
    return {
        "clone_head": head.stdout.strip(),
        "pinned": PINNED,
        "head_is_pinned": head.stdout.strip() == PINNED,
        "clone_clean": dirty.stdout.strip() == "",
        "frozen_files": rows["same"] + len(rows["changed"]) + len(rows["missing"]),
        "same": rows["same"],
        "changed": rows["changed"],
        "missing": rows["missing"],
        "ai_step_changed_since_freeze": ai_changed,
        "ai_step_changed_and_not_reviewed": ai_breaks,
        "drift_from_stage11_pin": pin_drift,
        "ok": not ai_breaks and not pin_drift and head.stdout.strip() == PINNED and dirty.stdout.strip() == "",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--clone", type=Path, default=CLONE)
    parser.add_argument("--json", type=Path)
    parser.add_argument("--write-pin", action="store_true", help="record eval/stage9-pin.json (once, at M1.5)")
    args = parser.parse_args()
    if args.write_pin:
        if PIN_FILE.exists():
            print(f"{PIN_FILE} exists; a pin is written once. Changing it is a decision record.", file=sys.stderr)
            return 1
        body = {
            "stage9_commit": PINNED,
            "hash": "SHA-256 of the file with CRLF turned into LF (Stage 9's evaluations/freeze.py rule)",
            "reviewed_changes_since_stage9_freeze": REVIEWED,
            "files_sha256_lf": pin_hashes(args.clone),
        }
        PIN_FILE.write_text(json.dumps(body, indent=1) + "\n", encoding="utf-8", newline="\n")
        print(f"wrote {PIN_FILE} ({len(body['files_sha256_lf'])} files)")
    result = check(args.clone)
    if args.json:
        args.json.write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8")
    print(f"clone at {result['clone_head'][:7]} (pinned {PINNED[:7]}), clean: {result['clone_clean']}")
    print(
        f"frozen files: {result['frozen_files']}; same {result['same']}; changed {len(result['changed'])}; "
        f"missing {len(result['missing'])}"
    )
    for path in result["changed"] + result["missing"]:
        tag = ("AI STEP, reviewed " if path in REVIEWED else "AI STEP, NOT REVIEWED ") if in_ai_step(path) else ""
        print(f"  differs from Stage 9's freeze: {tag}{path}")
    for path in result["drift_from_stage11_pin"]:
        print(f"  DRIFT from Stage 11's pin: {path}")
    print(
        "OK: pinned, clean, matches Stage 11's pin; every AI-step change since Stage 9's freeze is reviewed"
        if result["ok"]
        else "NOT OK: see the lines above"
    )
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
