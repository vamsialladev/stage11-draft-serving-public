"""D-021: the one faster-GPU experiment for arm C, unattended, pre-registered before any spend.

    vendor/stage9/.venv/Scripts/python.exe scripts/m6x_chain.py results/gpu/m6x-chain.log
    vendor/stage9/.venv/Scripts/python.exe scripts/m6x_chain.py results/gpu/m6x-chain-2.log --attempt 2

Attempt 2 (D-023): attempt 1's harness was killed during the raw load (the server had come up); per D-007 a killed
run is re-run and the original kept. Sessions and raw-load ids carry the attempt number; each session's maximum hours
shrink so its worst case fits what is left of the $8; the chain holds the machine awake itself and writes unbuffered.

What it does, in order (fixed in D-021 before any pod existed):
1. Starts **config 2 exactly as frozen** (`arms/c_selfhost/configs.yaml`, Qwen3-8B at the pinned revision, vLLM by
   digest) on one Secure Cloud GPU: L40S; if its create fails, A100 SXM 80 GB; then A100 PCIe 80 GB. Each session's
   worst case (price x maximum hours) must fit the experiment's $8 cap with what earlier sessions of it spent
   (`m6_pod.py up --exp-prefix m6x- --exp-cap-usd 8`); a watchdog deletes the pod at its deadline.
2. Waits for the server. A crash loop or no server in 30 minutes ends the experiment (a failed attempt, reported).
3. Raw load at 1, 2, 4, 8, 16, 32 in flight (the same mix as M6).
4. **The dev rule, unchanged:** DV-001 to DV-020, draft rate at least 90%. Below it: stop, tear down, report as
   measured. No retry, no other config, no tuning.
5. Only if it passes: sealed held-out x3, burst x3, 100 properties at 1 and 2 workers, the sweep, as M6 planned,
   each only if it fits before the pod's deadline.
6. Always: `down`, then proof of 0 pods and 0 network volumes. Last log line: CHAIN EXIT <n>.

Every run goes through `scripts/run_guarded.py` (60 s quiet start, kept awake). A killed or flagged run gets one
re-run (`<id>-rerun`, the original kept); a re-run that fails or is flagged stops the chain.
"""

from __future__ import annotations

import ctypes
import json
import math
import os
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PY = str(ROOT / "vendor" / "stage9" / ".venv" / "Scripts" / "python.exe")
CONFIG = "2"
EXP_PREFIX = "m6x-"
EXP_CAP_USD = 8.0
# (tag, RunPod gpu id, maximum hours): each worst case is within $8 at the 2026-11-29 list price
GPUS = (
    ("l40s", "NVIDIA L40S", 6.5),
    ("a100sxm", "NVIDIA A100-SXM4-80GB", 3.4),
    ("a100pcie", "NVIDIA A100 80GB PCIe", 3.4),
)
DEV_CASES = ",".join(f"DV-{i:03d}" for i in range(1, 21))
DEV_RULE = 0.90  # unchanged from M6 (docs/session-handoff.md, 2026-11-29, before any arm C result)
SAFETY_MIN = 8  # leave time for teardown before the watchdog fires
LIST_PRICES = {"NVIDIA L40S": 1.09, "NVIDIA A100-SXM4-80GB": 2.19, "NVIDIA A100 80GB PCIe": 2.09}  # 2026-11-29
ES_CONTINUOUS, ES_SYSTEM_REQUIRED, ES_DISPLAY_REQUIRED = 0x80000000, 0x00000001, 0x00000002


def hours_for(plan_hours: float, price: float, spent: float, cap: float = EXP_CAP_USD) -> float:
    """The session's maximum hours: the plan's, or less so that spent + price x hours stays within the cap."""
    room = math.floor(((cap - spent) / price) * 10) / 10 - 0.1  # a tenth of an hour under, for rounding
    return round(max(0.0, min(plan_hours, room)), 1)


def experiment_spent() -> float:
    lines = (ROOT / "results" / "spend-ledger.jsonl").read_text(encoding="utf-8").splitlines()
    rows = [json.loads(x) for x in lines if x.strip()]
    return round(
        sum(
            float(r["cost_usd"])
            for r in rows
            if r.get("kind") == "gpu" and str(r.get("run_id", "")).startswith(EXP_PREFIX)
        ),
        6,
    )


class Chain:
    def __init__(self, log: Path, attempt: int = 1) -> None:
        self.log_path = log
        self.attempt = attempt
        self.session: str | None = None
        self.tag = ""

    def log(self, msg: str) -> None:
        with self.log_path.open("a", encoding="utf-8") as f:
            f.write(f"{datetime.now(UTC):%H:%M:%S} {msg}\n")

    def call(self, args: list[str]) -> int:
        with self.log_path.open("a", encoding="utf-8") as f:
            return subprocess.run(
                args, cwd=ROOT, env=self.env(), stdout=f, stderr=subprocess.STDOUT, check=False
            ).returncode

    def record(self) -> dict:
        return json.loads((ROOT / "results" / "gpu" / f"{self.session}.json").read_text(encoding="utf-8"))

    def env(self) -> dict[str, str]:
        unbuffered = {"PYTHONUNBUFFERED": "1"}  # attempt 1's raw-load lines were lost in a buffer when it was killed
        if not self.session or not (ROOT / "results" / "gpu" / f"{self.session}.json").exists():
            return os.environ | unbuffered
        base = self.record().get("base_url", "")
        return (
            os.environ
            | unbuffered
            | {"S11_ARMC_BASE_URL": base, "S11_ARMC_MODEL": "Qwen/Qwen3-8B", "S11_ARMC_CONFIG": CONFIG}
        )

    def minutes_left(self) -> float:
        deadline = datetime.fromisoformat(self.record()["deadline_utc"])
        return (deadline - datetime.now(UTC)).total_seconds() / 60

    def fits(self, name: str, budget_min: float) -> bool:
        left = self.minutes_left()
        if left - SAFETY_MIN < budget_min:
            self.log(f"SKIP {name}: {left:.0f} min left before the deadline, needs up to {budget_min:.0f}")
            return False
        return True

    def up(self) -> bool:
        for tag, gpu, plan_hours in GPUS:
            self.session, self.tag = f"{EXP_PREFIX}{tag}-s{self.attempt}", tag
            hours = hours_for(plan_hours, LIST_PRICES[gpu], experiment_spent())
            if hours < 0.5:
                self.log(f"skip {gpu}: only {hours} h fit what is left of the ${EXP_CAP_USD:.0f} cap")
                continue
            self.log(f"up {self.session} on {gpu}, max {hours} h")
            code = self.call(
                [
                    PY,
                    "scripts/m6_pod.py",
                    "up",
                    "--config",
                    CONFIG,
                    "--gpu",
                    gpu,
                    "--max-hours",
                    str(hours),
                    "--session",
                    self.session,
                    "--exp-prefix",
                    EXP_PREFIX,
                    "--exp-cap-usd",
                    str(EXP_CAP_USD),
                ]
            )
            if code == 0:
                return True
            self.log(f"up {self.session} failed (exit {code}); trying the next GPU in D-021's order")
            self.down()  # the create may have left a pod; down deletes by name and writes the proof
        self.session = None
        return False

    def down(self) -> None:
        if self.session and (ROOT / "results" / "gpu" / f"{self.session}.json").exists():
            self.call([PY, "scripts/m6_pod.py", "down", "--session", self.session])
        else:
            self.call([PY, "scripts/m6_pod.py", "proof"])

    def flagged(self, run_id: str) -> bool:
        path = ROOT / "results" / "live" / run_id / "run-conditions.json"
        return (not path.exists()) or bool(json.loads(path.read_text(encoding="utf-8"))["flagged"])

    def driver(self, run_id: str, args: list[str]) -> int:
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
            "c",
            "--run-id",
            run_id,
            "--run-limit-usd",
            "0.01",
            "--confirm-paid",
        ]
        self.log(f"start {run_id} ({self.minutes_left():.0f} min left)")
        code = self.call(cmd)
        self.log(f"end {run_id} exit {code}")
        if code == 5:
            self.log(f"STOP: the machine never got quiet before {run_id}")
            raise SystemExit(5)
        return code

    def run(self, run_id: str, args: list[str], budget_min: float, *, is_rerun: bool = False) -> bool:
        if not self.fits(run_id, budget_min):
            return False
        code = self.driver(run_id, args)
        if code == 0 and not self.flagged(run_id):
            return True
        if is_rerun:
            self.log(f"STOP: re-run {run_id} {'failed' if code else 'flagged'}")
            raise SystemExit(6)
        self.log(f"{'KILLED' if code else 'FLAGGED'} {run_id}: re-running as {run_id}-rerun (the original is kept)")
        return self.run(f"{run_id}-rerun", args, budget_min, is_rerun=True)

    def draft_rate(self, run_id: str) -> float:
        for rid in (f"{run_id}-rerun", run_id):
            p = ROOT / "results" / "live" / rid / "summary.json"
            if p.exists():
                return float(json.loads(p.read_text(encoding="utf-8"))["draft_rate"])
        return 0.0

    def main(self) -> int:
        if not self.up():
            self.log("no GPU in D-021's list could be started: nothing measured")
            return 3
        code = self.call([PY, "scripts/m6_pod.py", "wait-ready", "--session", str(self.session)])
        if code != 0:
            self.log(f"wait-ready exit {code}: the server never came up; the experiment ends here (D-021)")
            return 4
        c = f"c{CONFIG}-{self.tag}"
        if self.fits("raw load", 30):
            self.log("start raw load")
            code = self.call(
                [PY, "scripts/m6_load.py", "--run-id", f"m6x-{c}-raw-{self.attempt}", "--levels", "1,2,4,8,16,32"]
            )
            self.log(f"end raw load exit {code}")
        dev = f"live-{c}-dev-1"
        self.run(
            dev, ["sequential", "--runtime", "live", "--dataset", "s9v1", "--split", "dev", "--cases", DEV_CASES], 30
        )
        rate = self.draft_rate(dev)
        self.log(f"DEV RULE: draft rate {rate:.2%} (rule >= {DEV_RULE:.0%}): {'PASS' if rate >= DEV_RULE else 'FAIL'}")
        if rate < DEV_RULE:
            self.log("dev rule failed: reported as measured, no sealed run, no further tuning (D-021)")
            return 0
        heldout = ["--runtime", "live", "--dataset", "sealed", "--split", "heldout"]
        for r in (1, 2, 3):
            self.run(f"live-{c}-heldout-r{r}", ["sequential", *heldout, "--run-number", str(r)], 60)
        for r in (1, 2, 3):
            self.run(
                f"live-{c}-burst-r{r}",
                ["load", *heldout, "--profile", "burst_10x_base", "--workers", "1", "--repetition", str(r)],
                30,
            )
        for w in (1, 2):
            self.run(
                f"live-{c}-group-w{w}", ["load", *heldout, "--profile", "group_100_properties", "--workers", str(w)], 35
            )
        self.run(f"live-{c}-sweep-1", ["sweep", *heldout, "--max-concurrency", "4"], 20)
        return 0


def main() -> int:
    attempt = int(sys.argv[3]) if len(sys.argv) > 3 and sys.argv[2] == "--attempt" else 1
    chain = Chain(Path(sys.argv[1]), attempt)
    if sys.platform == "win32":  # keep the machine out of standby for the chain's whole life (D-023)
        ctypes.windll.kernel32.SetThreadExecutionState(ES_CONTINUOUS | ES_SYSTEM_REQUIRED | ES_DISPLAY_REQUIRED)
    code = 1
    try:
        code = chain.main()
    except SystemExit as e:
        code = int(e.code or 0)
    except Exception as e:  # noqa: BLE001
        chain.log(f"ERROR {type(e).__name__}: {e}")
    finally:
        chain.down()
        chain.log(f"CHAIN EXIT {code}")
    return code


if __name__ == "__main__":
    sys.exit(main())
