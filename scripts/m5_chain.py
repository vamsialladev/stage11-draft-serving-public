"""M5: arm B's live runs on the sealed split, unattended, within the M5 cap (D-022).

    vendor/stage9/.venv/Scripts/python.exe scripts/m5_chain.py results/live/m5-chain.log

Order (fixed in D-022, matching what arm A ran in M2): sealed held-out x3 (sequential), stress x3 (sequential),
burst x3 (1 worker), 100 properties at 1 and 2 workers. Arm B sends only non-routine requests to the API (Claude
Haiku 5.5, arm A's provider behind an exact cache); template-routed requests cost nothing.

- **Cap:** arm B's API spend (ledger rows whose run id starts `live-b-`) plus a run's own limit must stay within
  **$0.60**, the plan's M5 envelope; otherwise the chain stops before that run. The driver also stops a run at its
  own limit (Stage 11's spend guard).
- **Integrity (D-007):** every run goes through `scripts/run_guarded.py` (60 s quiet start, kept awake). A killed or
  flagged run gets one re-run (`<id>-rerun`, the original kept); a re-run that fails or is flagged stops the chain.
- Last log line: CHAIN EXIT <n>.
"""

from __future__ import annotations

import json
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PY = str(ROOT / "vendor" / "stage9" / ".venv" / "Scripts" / "python.exe")
CAP_USD = 0.60
PREFIX = "live-b-"
HELDOUT = ["--runtime", "live", "--dataset", "sealed", "--split", "heldout"]
STRESS = ["--runtime", "live", "--dataset", "sealed", "--split", "stress"]


def plan() -> list[tuple[str, float, list[str]]]:
    """(run id, run limit in USD, driver arguments), in order."""
    out: list[tuple[str, float, list[str]]] = []
    for r in (1, 2, 3):
        out.append((f"{PREFIX}heldout-r{r}", 0.10, ["sequential", *HELDOUT, "--run-number", str(r)]))
    for r in (1, 2, 3):
        out.append((f"{PREFIX}stress-r{r}", 0.08, ["sequential", *STRESS, "--run-number", str(r)]))
    for r in (1, 2, 3):
        burst = ["load", *HELDOUT, "--profile", "burst_10x_base", "--workers", "1", "--repetition", str(r)]
        out.append((f"{PREFIX}burst-r{r}", 0.05, burst))
    for w in (1, 2):
        group = ["load", *HELDOUT, "--profile", "group_100_properties", "--workers", str(w)]
        out.append((f"{PREFIX}group-w{w}", 0.12, group))
    return out


def arm_b_spent(rows: list[dict]) -> float:
    return round(sum(float(r["cost_usd"]) for r in rows if str(r.get("run_id", "")).startswith(PREFIX)), 6)


def fits(spent: float, limit: float, cap: float = CAP_USD) -> bool:
    return spent + limit <= cap + 1e-9


class Chain:
    def __init__(self, log: Path) -> None:
        self.log_path = log

    def log(self, msg: str) -> None:
        with self.log_path.open("a", encoding="utf-8") as f:
            f.write(f"{datetime.now(UTC):%H:%M:%S} {msg}\n")

    def spent(self) -> float:
        lines = (ROOT / "results" / "spend-ledger.jsonl").read_text(encoding="utf-8").splitlines()
        return arm_b_spent([json.loads(x) for x in lines if x.strip()])

    def flagged(self, run_id: str) -> bool:
        path = ROOT / "results" / "live" / run_id / "run-conditions.json"
        return (not path.exists()) or bool(json.loads(path.read_text(encoding="utf-8"))["flagged"])

    def once(self, run_id: str, limit: float, args: list[str]) -> int:
        s = self.spent()
        if not fits(s, limit):
            self.log(f"STOP before {run_id}: arm B spent ${s} + limit ${limit} > cap ${CAP_USD}")
            raise SystemExit(3)
        self.log(f"waiting for quiet, then {run_id} (arm B spent ${s})")
        cmd = [
            PY,
            "scripts/run_guarded.py",
            "--run-dir",
            f"results/live/{run_id}",
            "--wait-quiet",
            "--quiet-window-s",
            "60",
            "--max-wait-min",
            "20",
            "--",
            PY,
            "-m",
            "bench.driver",
            *args,
            "--arm",
            "b",
            "--run-id",
            run_id,
            "--run-limit-usd",
            str(limit),
            "--confirm-paid",
        ]
        with self.log_path.open("a", encoding="utf-8") as f:
            code = subprocess.run(cmd, cwd=ROOT, stdout=f, stderr=subprocess.STDOUT, check=False).returncode
        self.log(f"end {run_id} exit {code} (arm B spent ${self.spent()})")
        if code == 5:
            self.log(f"STOP: the machine never got quiet before {run_id}")
            raise SystemExit(5)
        return code

    def run(self, run_id: str, limit: float, args: list[str], *, is_rerun: bool = False) -> None:
        code = self.once(run_id, limit, args)
        if code == 0 and not self.flagged(run_id):
            return
        if is_rerun:
            self.log(f"STOP: re-run {run_id} {'failed' if code else 'flagged'}")
            raise SystemExit(6)
        self.log(f"{'KILLED' if code else 'FLAGGED'} {run_id}: re-running as {run_id}-rerun (the original is kept)")
        self.run(f"{run_id}-rerun", limit, args, is_rerun=True)

    def main(self) -> int:
        for run_id, limit, args in plan():
            self.run(run_id, limit, args)
        self.log(f"ALL DONE (arm B spent ${self.spent()})")
        return 0


def main() -> int:
    chain = Chain(Path(sys.argv[1]))
    try:
        code = chain.main()
    except SystemExit as exc:
        code = int(exc.code or 0)
    except Exception as exc:  # noqa: BLE001
        chain.log(f"CHAIN ERROR {type(exc).__name__}: {exc}")
        code = 9
    chain.log(f"CHAIN EXIT {code}")
    return code


if __name__ == "__main__":
    sys.exit(main())
