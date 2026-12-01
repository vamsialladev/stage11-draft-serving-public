"""Run one benchmark command so the machine can't spoil it quietly (M2 lessons, docs/decisions.md D-007).

    python scripts/run_guarded.py --run-dir results/live/<run-id> [--wait-quiet] -- <command ...>

1. **Quiet start** (`--wait-quiet`): waits until the whole machine's CPU load, averaged over 5 minutes, is under 35%
   (up to `--max-wait-min`), so a run doesn't start in a lull between bursts of other work (another session's tests).
2. **Awake:** `SetThreadExecutionState(ES_CONTINUOUS | ES_SYSTEM_REQUIRED | ES_DISPLAY_REQUIRED)` for this process
   only, released when it ends. No power setting is changed. (A closed lid or a manual Sleep still sleeps.) Modern
   Standby starts when the display turns off, hence ES_DISPLAY_REQUIRED.
3. **Log to a file**, `<run-dir>.log`, never to a pipe a reader can close (a closed pipe killed run 3).
4. **Conditions record**, `<run-dir>/run-conditions.json`: the machine's CPU load every 5 s (from `GetSystemTimes`:
   no process started, nothing added to the load), and every power event in the run's window from the System log
   (Kernel-Power 42 sleep, 107 resume, 506/507 Modern Standby, 172 connectivity). The run is **flagged** if any power
   event happened, or if 25% or more of its samples show the machine at 80% load or more. The M2 rule: a flagged run
   is re-run under a new ID, and the flagged one is kept and labelled.
5. Exits non-zero if the run folder has no manifest (the run didn't finish), 5 if the machine never got quiet.
"""

from __future__ import annotations

import argparse
import ctypes
import json
import subprocess
import sys
import threading
import time
from datetime import UTC, datetime
from pathlib import Path

ES_CONTINUOUS, ES_SYSTEM_REQUIRED, ES_DISPLAY_REQUIRED = 0x80000000, 0x00000001, 0x00000002
POWER_IDS = (42, 107, 506, 507, 172)
QUIET_PCT, QUIET_WINDOW_S = 35.0, 300  # 5 minutes: the other sessions load the machine in bursts
BUSY_PCT, BUSY_SHARE = 80.0, 0.25
SAMPLE_S = 5.0


class _FileTime(ctypes.Structure):
    _fields_ = (("low", ctypes.c_uint32), ("high", ctypes.c_uint32))

    def value(self) -> int:
        return (self.high << 32) | self.low


def system_times() -> tuple[int, int] | None:
    """(idle, total) in 100 ns units since boot, or None off Windows."""
    if sys.platform != "win32":
        return None
    idle, kernel, user = _FileTime(), _FileTime(), _FileTime()
    ctypes.windll.kernel32.GetSystemTimes(ctypes.byref(idle), ctypes.byref(kernel), ctypes.byref(user))
    return idle.value(), kernel.value() + user.value()  # kernel time includes idle time


def load_between(a: tuple[int, int] | None, b: tuple[int, int] | None) -> float | None:
    if a is None or b is None or b[1] == a[1]:
        return None
    return round(100.0 * (1 - (b[0] - a[0]) / (b[1] - a[1])), 1)


class Sampler(threading.Thread):
    def __init__(self) -> None:
        super().__init__(daemon=True)
        self.samples: list[dict[str, float | str]] = []
        self._stop = threading.Event()

    def run(self) -> None:
        last = system_times()
        while not self._stop.wait(SAMPLE_S):
            now = system_times()
            pct = load_between(last, now)
            last = now
            if pct is not None:
                self.samples.append({"utc": datetime.now(UTC).strftime("%H:%M:%S"), "cpu_pct": pct})

    def stop(self) -> None:
        self._stop.set()


def wait_quiet(max_wait_s: float, window_s: float = QUIET_WINDOW_S) -> tuple[bool, float]:
    """True once one window's average is under QUIET_PCT; returns the waited seconds."""
    started = time.monotonic()
    while time.monotonic() - started < max_wait_s:
        a = system_times()
        time.sleep(window_s)
        pct = load_between(a, system_times())
        if pct is None or pct < QUIET_PCT:
            return True, time.monotonic() - started
    return False, time.monotonic() - started


def _awake(on: bool) -> None:
    if sys.platform == "win32":
        flags = ES_CONTINUOUS | (ES_SYSTEM_REQUIRED | ES_DISPLAY_REQUIRED if on else 0)
        ctypes.windll.kernel32.SetThreadExecutionState(flags)


def power_events(start: datetime, end: datetime) -> list[dict[str, str]]:
    if sys.platform != "win32":
        return []
    ids = ",".join(str(i) for i in POWER_IDS)
    script = (
        f"$s=[datetime]::Parse('{start.isoformat()}').ToLocalTime(); "
        f"$e=[datetime]::Parse('{end.isoformat()}').ToLocalTime(); "
        "Get-WinEvent -FilterHashtable @{LogName='System'; StartTime=$s; EndTime=$e} -ErrorAction SilentlyContinue | "
        f"Where-Object {{ $_.ProviderName -eq 'Microsoft-Windows-Kernel-Power' -and @({ids}) -contains $_.Id }} | "
        "ForEach-Object { $_.TimeCreated.ToUniversalTime().ToString('yyyy-MM-ddTHH:mm:ss.fffZ') + ' ' + $_.Id }"
    )
    out = subprocess.run(["powershell", "-NoProfile", "-Command", script], capture_output=True, text=True, check=False)
    rows = []
    for line in out.stdout.splitlines():
        if line.strip():
            stamp, _, event = line.strip().partition(" ")
            rows.append({"utc": stamp, "event_id": event})
    return sorted(rows, key=lambda r: r["utc"])


def conditions(samples: list[dict[str, float | str]], events: list[dict[str, str]]) -> dict[str, object]:
    loads = sorted(float(s["cpu_pct"]) for s in samples)
    busy = sum(1 for x in loads if x >= BUSY_PCT)
    busy_share = round(busy / len(loads), 3) if loads else 0.0
    return {
        "cpu_samples": len(loads),
        "cpu_pct_p50": loads[len(loads) // 2] if loads else None,
        "cpu_pct_max": loads[-1] if loads else None,
        "busy_share": busy_share,
        "power_events": events,
        "flagged": bool(events) or busy_share >= BUSY_SHARE,
        "flag_reasons": (["power events"] if events else []) + (["machine busy"] if busy_share >= BUSY_SHARE else []),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python scripts/run_guarded.py")
    parser.add_argument("--run-dir", type=Path, required=True)
    parser.add_argument("--wait-quiet", action="store_true")
    parser.add_argument("--max-wait-min", type=float, default=90.0)
    parser.add_argument(
        "--quiet-window-s",
        type=float,
        default=QUIET_WINDOW_S,
        help="averaging window for the quiet start (default 300 s for a shared machine; 60 s when it's dedicated)",
    )
    parser.add_argument("command", nargs=argparse.REMAINDER)
    args = parser.parse_args(argv)
    command = args.command[1:] if args.command[:1] == ["--"] else args.command
    if command and Path(command[0]).exists():
        command[0] = str(Path(command[0]).resolve())  # Windows CreateProcess won't resolve a relative POSIX path
    waited = 0.0
    if args.wait_quiet:
        quiet, waited = wait_quiet(args.max_wait_min * 60, args.quiet_window_s)
        if not quiet:
            print(json.dumps({"quiet": False, "waited_s": round(waited)}))
            return 5
    log = args.run_dir.with_suffix(".log")
    log.parent.mkdir(parents=True, exist_ok=True)
    start = datetime.now(UTC)
    sampler = Sampler()
    sampler.start()
    _awake(True)
    try:
        with log.open("w", encoding="utf-8") as out:
            code = subprocess.run(command, stdout=out, stderr=subprocess.STDOUT, check=False).returncode
    finally:
        _awake(False)
        sampler.stop()
    end = datetime.now(UTC)
    finished = (args.run_dir / "manifest.json").exists()
    record = {
        "command_exit": code,
        "started_utc": start.isoformat(),
        "ended_utc": end.isoformat(),
        "waited_for_quiet_s": round(waited),
        "finished": finished,
        **conditions(sampler.samples, power_events(start, end)),
        "cpu_series": sampler.samples,
    }
    if finished:
        (args.run_dir / "run-conditions.json").write_text(json.dumps(record, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in record.items() if k != "cpu_series"}))
    return 0 if finished and code == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
