"""An arm's freeze: hashes of everything that decides its behaviour and its measurement (M1.5 rules).

    vendor/stage9/.venv/Scripts/python.exe -m s11.freeze --arm a_api --write   # once, before the first sealed run
    vendor/stage9/.venv/Scripts/python.exe -m s11.freeze --arm a_api           # check

A live run on the sealed split refuses unless the arm matches its freeze, the Stage 9 pin check passes, and the
working tree is clean (results excepted), so its manifest's commit says exactly what ran.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

from s11.paths import ROOT

COMMON = ("s11", "bench", "targets.yaml", "eval/stage9-pin.json", "eval/sealed/manifest.json")


def _files(arm: str) -> list[Path]:
    out: list[Path] = []
    for entry in (*COMMON, f"arms/{arm}", "arms/__init__.py"):
        path = ROOT / entry
        if path.is_dir():
            out += [
                p for p in path.rglob("*") if p.is_file() and "__pycache__" not in p.parts and p.name != "freeze.json"
            ]
        elif path.is_file():
            out.append(path)
    return sorted(out)


def hashes(arm: str) -> dict[str, str]:
    return {
        p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
        for p in _files(arm)
    }


def freeze_file(arm: str) -> Path:
    return ROOT / "arms" / arm / "freeze.json"


def differences(arm: str) -> list[str]:
    path = freeze_file(arm)
    if not path.exists():
        return [f"{path.relative_to(ROOT).as_posix()} is missing: the arm isn't frozen"]
    frozen = json.loads(path.read_text(encoding="utf-8"))["files_sha256_lf"]
    now = hashes(arm)
    return sorted(p for p in set(frozen) | set(now) if frozen.get(p) != now.get(p))


def tree_dirty() -> list[str]:
    out = subprocess.run(
        ["git", "-C", str(ROOT), "status", "--porcelain", "--", ".", ":!results"],
        capture_output=True,
        text=True,
        check=False,
    ).stdout
    return [line for line in out.splitlines() if line.strip()]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--arm", required=True)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args(argv)
    if args.write:
        body = {"arm": args.arm, "hash": "SHA-256, CRLF as LF", "files_sha256_lf": hashes(args.arm)}
        freeze_file(args.arm).write_text(json.dumps(body, indent=1) + "\n", encoding="utf-8", newline="\n")
        print(f"froze {args.arm}: {len(body['files_sha256_lf'])} files")
        return 0
    diffs = differences(args.arm)
    print("frozen and unchanged" if not diffs else "CHANGED since the freeze:\n  " + "\n  ".join(diffs))
    return 0 if not diffs else 1


if __name__ == "__main__":
    sys.exit(main())
