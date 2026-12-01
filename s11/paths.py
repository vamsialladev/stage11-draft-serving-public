"""Where things are. Stage 9 is imported from the pinned clone, never from its own checkout (D-001)."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STAGE9 = ROOT / "vendor" / "stage9"
RESULTS = ROOT / "results"
SEALED = ROOT / "eval" / "sealed"
SEALED_WORK = ROOT / "eval" / "_sealed_work"  # git-ignored: the regenerated world for the sealed split
LEDGER = RESULTS / "spend-ledger.jsonl"
TARGETS = ROOT / "targets.yaml"


def use_stage9() -> Path:
    """Put the pinned clone first on the import path. Idempotent."""
    if not (STAGE9 / "app").is_dir():
        raise RuntimeError(f"no pinned Stage 9 clone at {STAGE9}: see docs/decisions.md D-001")
    path = str(STAGE9)
    if path not in sys.path:
        sys.path.insert(0, path)
    return STAGE9
