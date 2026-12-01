"""Free network probe: how long a round trip to the model API's edge takes from this machine (no key, no cost).

    vendor/stage9/.venv/Scripts/python.exe scripts/network_probe.py --run-id net-probe-2026-11-29

Sends unauthenticated `GET /v1/models` to https://api.anthropic.com over one kept-alive connection. The edge answers
401 at once, so nothing is billed and no model runs. Measures: the first request (DNS + TCP + TLS + round trip) and
then `--samples` reused-connection round trips. A model call pays the reused round trip at least once (the request
and the streamed answer share one connection). Writes `results/local/<run-id>/probe.json`.
"""

from __future__ import annotations

import argparse
import json
import platform
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from s11.stats import summary  # noqa: E402

URL = "https://api.anthropic.com/v1/models"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--samples", type=int, default=30)
    args = parser.parse_args(argv)
    folder = ROOT / "results" / "local" / args.run_id
    if folder.exists():
        print(f"REFUSED: {folder} exists")
        return 2
    statuses, reused = [], []
    with httpx.Client(timeout=10, trust_env=False, headers={"anthropic-version": "2023-06-01"}) as client:
        t0 = time.perf_counter()
        first = client.get(URL)
        first_s = time.perf_counter() - t0
        statuses.append(first.status_code)
        for _ in range(args.samples):
            t = time.perf_counter()
            r = client.get(URL)
            reused.append(time.perf_counter() - t)
            statuses.append(r.status_code)
            time.sleep(0.5)
    if any(s == 200 for s in statuses):
        print("unexpected 200 without a key: stopping")
        return 3
    folder.mkdir(parents=True)
    out = {
        "run_id": args.run_id,
        "at_utc": datetime.now(UTC).isoformat(timespec="seconds"),
        "url": URL,
        "auth": "none (expected 401; nothing billed)",
        "machine": f"{platform.system()} {platform.release()}, home Wi-Fi (owner's laptop)",
        "statuses": sorted(set(statuses)),
        "first_request_s": round(first_s, 4),
        "reused_round_trip_s": summary([round(x, 4) for x in reused]),
    }
    (folder / "probe.json").write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    rt = out["reused_round_trip_s"]
    print(f"first {first_s:.3f} s; reused round trip p50 {rt['p50']:.3f} s, p95 {rt['p95']:.3f} s (n={rt['n']})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
