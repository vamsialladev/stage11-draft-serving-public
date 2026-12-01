"""D-026's dev check: `bench.driver` on Stage 9's **public** `s9v1` stress split.

    vendor/stage9/.venv/Scripts/python.exe scripts/run_s9_stress.py sequential --runtime live --dataset s9v1 \
        --split stress --arm b --keep-text --run-id <id> --run-limit-usd 0.06 --confirm-paid

`s11/datasets.py` lists only dev and validation for `s9v1`, and it's in every arm's freeze. The stress file is already
regenerated and checked byte for byte against Stage 9's committed manifest with the rest of `s9v1`, so this wrapper
only adds "stress" to that list for this process. The sealed split and its checks are untouched.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path.cwd() if (Path.cwd() / "bench" / "driver.py").exists() else Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from s11 import datasets  # noqa: E402

datasets.SPLITS["s9v1"] = (*datasets.SPLITS["s9v1"], "stress")

from bench import driver  # noqa: E402

if __name__ == "__main__":
    sys.exit(driver.main(sys.argv[1:]))
