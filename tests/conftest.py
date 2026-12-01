"""Stage 11 tests run with Stage 9's locked environment: vendor/stage9/.venv/Scripts/python.exe -m pytest."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

STAGE9_READY = (ROOT / "vendor" / "stage9" / "app").is_dir()
if STAGE9_READY:
    from s11.paths import use_stage9

    use_stage9()

collect_ignore_glob = [] if STAGE9_READY else ["test_timing.py", "test_spend.py", "test_runtime*.py", "test_driver*.py"]
# ---- added by the public snapshot export (scripts/export_public.py in the private repo) ----
# These tests read the private sealed split or the per-case files of sealed runs, which aren't published. They run in
# the private repo's CI; here they're skipped with that reason, never deleted or weakened.
PRIVATE_ONLY = {
    "tests/test_compare_arms.py::test_arm_a_against_itself_on_stored_runs",  # reads sealed runs' per-case results
}


def pytest_collection_modifyitems(config, items):
    import pytest

    for item in items:
        if item.nodeid.split("[")[0] in PRIVATE_ONLY:
            item.add_marker(pytest.mark.skip(reason="needs the private sealed split (published snapshot)"))
