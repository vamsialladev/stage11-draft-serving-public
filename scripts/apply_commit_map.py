"""Point run records at the rewritten commits (2026-11-27, D-012). Idempotent; reads only the map and the records.

    python -I scripts/apply_commit_map.py            # update results/**/manifest.json and docs/verification-log.md
    python -I scripts/apply_commit_map.py --check    # exit 1 if any record still cites an old hash

Every commit was rewritten once, to change the author and committer email to the GitHub noreply address (no file
content changed: every tree is identical). `docs/commit-map.json` maps each old hash to its new one. A manifest's
`stage11_commit` becomes the new hash, and the old one is kept beside it as `stage11_commit_before_email_rewrite`,
so nothing is lost.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MAP = ROOT / "docs" / "commit-map.json"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)
    pairs: dict[str, str] = json.loads(MAP.read_text(encoding="utf-8"))
    stale, changed = [], []
    for manifest in sorted((ROOT / "results").rglob("manifest.json")):
        raw = manifest.read_bytes()  # records are kept byte for byte (.gitattributes): change only the cited hash
        old = json.loads(raw).get("stage11_commit")
        if old in pairs:
            stale.append(manifest.relative_to(ROOT).as_posix())
            if not args.check:
                eol = b"\r\n" if b"\r\n" in raw else b"\n"
                line = f'"stage11_commit": "{old}",'.encode()
                if raw.count(line) != 1:
                    raise SystemExit(f"{manifest}: expected one stage11_commit line")
                indent = raw[: raw.index(line)].rsplit(eol, 1)[-1]
                new_lines = (
                    f'"stage11_commit": "{pairs[old]}",'.encode() + eol + indent
                    + f'"stage11_commit_before_email_rewrite": "{old}",'.encode()
                )  # fmt: skip
                manifest.write_bytes(raw.replace(line, new_lines))
                changed.append(manifest.relative_to(ROOT).as_posix())
    log = ROOT / "docs" / "verification-log.md"
    text = log.read_text(encoding="utf-8")
    for old, new in pairs.items():
        pattern = re.compile(r"(?<!was )`" + old[:7] + r"`")
        if pattern.search(text):
            stale.append(f"docs/verification-log.md ({old[:7]})")
            text = pattern.sub(f"`{new[:7]}` (was `{old[:7]}` before the email rewrite)", text)
    if not args.check:
        log.write_text(text, encoding="utf-8", newline="\n")
        print(
            f"updated {len(changed)} manifests"
            + (", the verification log" if any("verification" in s for s in stale) else "")
        )
        return 0
    print("\n".join(stale) if stale else "no record cites an old hash")
    return 1 if stale else 0


if __name__ == "__main__":
    sys.exit(main())
