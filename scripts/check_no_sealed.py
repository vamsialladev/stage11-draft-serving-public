"""Fail if sealed evaluation data appears anywhere in this public snapshot.

    python -I scripts/check_no_sealed.py [repo root]

This repository is a published snapshot of a private working repo. The comparison split (80 held-out + 30 stress
synthetic cases and their labels) stays private, so results here can't be tuned toward it. The check can't hold the
data it guards, so it uses:
1. **Fingerprints:** `scripts/sealed_fingerprints.json` holds SHA-256 hashes of every normalised sentence (16+
   characters) of the sealed cases, labels and documents that doesn't also occur in Stage 9's public data. Every text
   file here is split and normalised the same way; any match fails.
2. **Label files:** any file holding the label schema's `"expected_outcome"` key, or any path under `eval/sealed/`.
3. **Seeds:** a seed written as a literal, other than Stage 9's public one (20261102). The sealed seed would
   regenerate the split with Stage 9's public generator.

Standard library only. Exit 0 when clean, 1 with every finding listed (path and line, never the matched text).
"""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

SPLIT = re.compile(r"[.!?\n\"\\]+|\\n")
SEED_LITERAL = re.compile(r"(?i)\bseed\b[^\n]{0,40}?\b(\d{6,})\b|\bSEED\s*=\s*(\d{6,})")
PUBLIC_SEEDS = {"20261102", "20261128"}  # Stage 9's public splits; the raw-load prompt mix (synthetic words)
SKIP_DIRS = {
    ".git",
    "vendor",
    ".venv",
    "__pycache__",
    ".ruff_cache",
    ".pytest_cache",
    "node_modules",
    "_s9v1_work",
    "_sealed_work",
}
SELF = {"scripts/check_no_sealed.py", "scripts/sealed_fingerprints.json", "tests/test_public_snapshot.py"}


def normalise(sentence: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]+", " ", sentence.lower())).strip()


def _files(root: Path) -> list[Path]:
    """Tracked files in a git checkout (what would be published); every file otherwise, minus generated folders."""
    if (root / ".git").exists():
        out = subprocess.run(["git", "-C", str(root), "ls-files", "-z"], capture_output=True, check=False).stdout
        if out:
            return sorted(root / p for p in out.decode("utf-8").split("\0") if p)
    return sorted(root.rglob("*"))


def scan(root: Path) -> list[str]:
    spec = json.loads((root / "scripts" / "sealed_fingerprints.json").read_text(encoding="utf-8"))
    prints, min_len = set(spec["sha256"]), int(spec["min_length"])
    findings: list[str] = []
    for path in _files(root):
        rel = path.relative_to(root).as_posix()
        if not path.is_file() or SKIP_DIRS & set(path.relative_to(root).parts) or rel in SELF:
            continue
        if rel.startswith("eval/sealed/"):
            findings.append(f"{rel}: the sealed split's folder must not be in the public repo")
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        if '"expected_outcome"' in text:
            findings.append(f"{rel}: holds a label file's `expected_outcome` key")
        for n, line in enumerate(text.splitlines(), 1):
            for part in SPLIT.split(line):
                norm = normalise(part)
                if len(norm) >= min_len and hashlib.sha256(norm.encode("utf-8")).hexdigest() in prints:
                    findings.append(f"{rel}:{n}: a sentence from the sealed split")
            for m in SEED_LITERAL.finditer(line):
                value = m.group(1) or m.group(2)
                if value not in PUBLIC_SEEDS:
                    findings.append(f"{rel}:{n}: a seed literal that isn't Stage 9's public one")
    return findings


def main(argv: list[str]) -> int:
    root = Path(argv[1]).resolve() if len(argv) > 1 else Path(__file__).resolve().parents[1]
    findings = scan(root)
    if findings:
        print(f"FAIL: {len(findings)} finding(s) of sealed data", file=sys.stderr)
        for f in findings[:200]:
            print("  " + f, file=sys.stderr)
        return 1
    print("check_no_sealed: clean (no sealed sentence, label file or private seed)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
