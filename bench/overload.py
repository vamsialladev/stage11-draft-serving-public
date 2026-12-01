"""The overload drill (M4): measure what the backend can serve, then send 3x that and check the gateway holds.

    python -m bench.overload --backend fake --run-id local-overload-fake-1          # SIMULATED backend, $0
    python -m bench.overload --backend url --url http://127.0.0.1:8081 --model local --run-id local-overload-llama-1

Step 1, capacity: a closed loop at the gateway's `max_in_flight` for `--capacity-requests` requests gives completions
per second (C). Step 2, overload: Poisson arrivals at 3 x C for `--seconds`, from several callers whose own rate limit
isn't the binding one. Pass criteria, declared here before any run:

1. no status outside 200 / 429 / 503 / 504 (no unplanned 5xx, no crash);
2. every 429 and 503 has `Retry-After`;
3. refusals are fast: 95% of 429/503 answered within 200 ms;
4. the backend never runs more than its capacity, and the gateway's queue never passes `max_queue`;
5. accepted requests keep their deadline: 95% of 200s finish within it;
6. no capacity is wasted: completions per second during overload are at least 90% of C.

Results: `results/local/<run-id>/` (manifest, requests.jsonl, summary.md). Local numbers are behaviour, not capacity.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import random
import sys
import time
from contextlib import ExitStack
from datetime import UTC, datetime
from typing import Any

import httpx

from gateway.app import create_app
from gateway.config import Backend, Caller, GatewayConfig, key_hash
from gateway.fake_backend import create_fake
from gateway.serving import served
from s11.paths import RESULTS
from s11.stats import nearest_rank, summary

CRITERIA = {
    "allowed_statuses": [200, 429, 503, 504],
    "refusal_p95_ms_max": 200,
    "accepted_within_deadline_share_min": 0.95,
    "goodput_share_of_capacity_min": 0.90,
}
PROMPT = {
    "messages": [{"role": "user", "content": "Reply with a short sentence about a hotel stay."}],
    "max_tokens": 32,
}


async def _one(client: httpx.AsyncClient, url: str, key: str, deadline_ms: int, sent_at: float) -> dict[str, Any]:
    try:
        r = await client.post(
            f"{url}/v1/chat/completions",
            json=PROMPT,
            headers={"Authorization": f"Bearer {key}", "X-Request-Deadline-Ms": str(deadline_ms)},
            timeout=deadline_ms / 1000 + 5,
        )
        status, retry = r.status_code, r.headers.get("Retry-After")
        outcome = (r.json().get("error") or {}).get("type") if status != 200 else "ok"
    except httpx.HTTPError as exc:
        status, retry, outcome = -1, None, type(exc).__name__
    done = time.perf_counter()
    return {"sent_s": round(sent_at, 3), "status": status, "latency_ms": round((done - sent_at) * 1000, 1),
            "retry_after": retry, "outcome": outcome, "done_s": round(done, 3)}  # fmt: skip


async def capacity(url: str, key: str, workers: int, requests: int, deadline_ms: int) -> dict[str, Any]:
    async with httpx.AsyncClient(trust_env=False, limits=httpx.Limits(max_connections=200)) as client:
        queue: asyncio.Queue[int] = asyncio.Queue()
        for n in range(requests):
            queue.put_nowait(n)
        rows: list[dict[str, Any]] = []

        async def worker() -> None:
            while not queue.empty():
                queue.get_nowait()
                rows.append(await _one(client, url, key, deadline_ms, time.perf_counter()))

        start = time.perf_counter()
        await asyncio.gather(*(worker() for _ in range(workers)))
        elapsed = time.perf_counter() - start
    ok = [r for r in rows if r["status"] == 200]
    return {
        "requests": requests,
        "ok": len(ok),
        "seconds": round(elapsed, 3),
        "completions_per_s": round(len(ok) / elapsed, 4),
        "latency_ms": summary([r["latency_ms"] for r in ok]),
    }


async def overload(url: str, keys: list[str], rate_per_s: float, seconds: float, deadline_ms: int,
                   seed: int) -> tuple[list[dict[str, Any]], float]:  # fmt: skip
    rng = random.Random(seed)
    async with httpx.AsyncClient(trust_env=False, limits=httpx.Limits(max_connections=500)) as client:
        tasks = []
        start = time.perf_counter()
        t = 0.0
        while True:
            t += rng.expovariate(rate_per_s)
            if t >= seconds:
                break
            delay = start + t - time.perf_counter()
            if delay > 0:
                await asyncio.sleep(delay)
            key = keys[len(tasks) % len(keys)]
            tasks.append(asyncio.create_task(_one(client, url, key, deadline_ms, time.perf_counter())))
        rows = await asyncio.gather(*tasks)
    for row in rows:
        row["sent_s"] = round(row["sent_s"] - start, 3)
        row["done_s"] = round(row["done_s"] - start, 3)
    return list(rows), seconds


def judge(rows: list[dict[str, Any]], cap: float, seconds: float, deadline_ms: int, gw: dict, backend: dict,
          config: GatewayConfig, backend_capacity: int | None) -> dict[str, Any]:  # fmt: skip
    statuses: dict[int, int] = {}
    for r in rows:
        statuses[r["status"]] = statuses.get(r["status"], 0) + 1
    refused = [r for r in rows if r["status"] in (429, 503)]
    accepted = [r for r in rows if r["status"] == 200]
    in_window = [r for r in accepted if r["done_s"] <= seconds]
    goodput = len(in_window) / seconds
    refusal_p95 = nearest_rank([r["latency_ms"] for r in refused], 0.95)
    checks = {
        "1_only_planned_statuses": all(s in CRITERIA["allowed_statuses"] for s in statuses),
        "2_retry_after_on_every_refusal": all(r["retry_after"] for r in refused),
        "3_refusals_fast": refusal_p95 is not None and refusal_p95 <= CRITERIA["refusal_p95_ms_max"],
        "4_backend_and_queue_bounded": gw["peak_waiting"] <= config.max_queue
        and (backend_capacity is None or backend.get("peak_running", 0) <= backend_capacity),
        "5_accepted_keep_deadline": bool(accepted)
        and sum(r["latency_ms"] <= deadline_ms for r in accepted) / len(accepted)
        >= CRITERIA["accepted_within_deadline_share_min"],
        "6_no_capacity_wasted": goodput >= CRITERIA["goodput_share_of_capacity_min"] * cap,
    }
    return {
        "statuses": statuses,
        "requests": len(rows),
        "accepted": len(accepted),
        "refused_429_503": len(refused),
        "refusal_latency_ms": summary([r["latency_ms"] for r in refused]),
        "accepted_latency_ms": summary([r["latency_ms"] for r in accepted]),
        "goodput_per_s": round(goodput, 4),
        "capacity_per_s": cap,
        "goodput_share_of_capacity": round(goodput / cap, 4) if cap else None,
        "gateway_stats": gw,
        "backend_stats": backend,
        "checks": checks,
        "passed": all(checks.values()),
    }


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="python -m bench.overload")
    p.add_argument("--backend", choices=("fake", "url"), required=True)
    p.add_argument("--url", default="")
    p.add_argument("--model", default="local")
    p.add_argument("--run-id", required=True)
    p.add_argument("--max-in-flight", type=int, default=2)
    p.add_argument("--max-queue", type=int, default=4)
    p.add_argument("--multiple", type=float, default=3.0)
    p.add_argument("--seconds", type=float, default=60.0)
    p.add_argument("--capacity-requests", type=int, default=20)
    p.add_argument("--deadline-ms", type=int, default=10_000)
    p.add_argument("--seed", type=int, default=11_404)
    args = p.parse_args(argv)
    out = RESULTS / "local" / args.run_id
    if out.exists() and any(out.iterdir()):
        print(f"{out} exists: results are written once")
        return 2
    keys = [f"s11gw_overload_{i}" for i in range(4)]  # throwaway, in memory only, for this drill
    callers = tuple(Caller(f"load-{i}", key_hash(k), 1000.0, 1000) for i, k in enumerate(keys))
    started = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%S.%fZ")
    with ExitStack() as stack:
        fake_stats = None
        if args.backend == "fake":
            app, fake_stats = create_fake(capacity=args.max_in_flight, prefill_s=0.2, tokens_per_s=50, out_tokens=40)
            backend_url = stack.enter_context(served(app))
            label = "SIMULATED backend (gateway/fake_backend.py): behaviour only"
        else:
            backend_url = args.url
            label = f"Local backend at {args.url}: behaviour only, never capacity numbers"
        out.mkdir(parents=True, exist_ok=True)
        config = GatewayConfig(
            callers=callers,
            primary=Backend("primary", backend_url, args.model, 60.0),
            max_in_flight=args.max_in_flight,
            max_queue=args.max_queue,
            default_deadline_s=args.deadline_ms / 1000,
            log_path=str(out / "gateway.jsonl"),
        )
        gw_url = stack.enter_context(served(create_app(config)))
        cap = asyncio.run(capacity(gw_url, keys[0], args.max_in_flight, args.capacity_requests, args.deadline_ms))
        rate = args.multiple * cap["completions_per_s"]
        rows, seconds = asyncio.run(overload(gw_url, keys, rate, args.seconds, args.deadline_ms, args.seed))
        gw = httpx.get(f"{gw_url}/stats", timeout=5, trust_env=False).json()
        backend = fake_stats.__dict__ | {"traceparents": len(fake_stats.traceparents)} if fake_stats else {}
    verdict = judge(rows, cap["completions_per_s"], seconds, args.deadline_ms, gw, backend, config,
                    args.max_in_flight if fake_stats else None)  # fmt: skip
    manifest = {
        "run_id": args.run_id, "label": label + ". Simulated engagement, synthetic data.", "started_at_utc": started,
        "backend": args.backend, "max_in_flight": args.max_in_flight, "max_queue": args.max_queue,
        "multiple": args.multiple, "overload_rate_per_s": round(rate, 4), "seconds": seconds,
        "deadline_ms": args.deadline_ms, "seed": args.seed, "criteria": CRITERIA, "capacity": cap, "result": verdict,
    }  # fmt: skip
    (out / "manifest.json").write_text(json.dumps(manifest, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    with (out / "requests.jsonl").open("w", encoding="utf-8", newline="\n") as f:
        for row in rows:
            f.write(json.dumps(row, sort_keys=True) + "\n")
    lines = [
        f"# Overload drill {args.run_id}",
        "",
        f"> {manifest['label']}",
        "",
        f"- Capacity (closed loop at {args.max_in_flight}): {cap['completions_per_s']} completions/s "
        f"({cap['ok']}/{cap['requests']} ok in {cap['seconds']} s)",
        f"- Overload: {args.multiple}x = {rate:.3f} requests/s for {seconds:.0f} s: {verdict['requests']} requests",
        f"- Statuses: {verdict['statuses']}",
        f"- Goodput {verdict['goodput_per_s']}/s = {verdict['goodput_share_of_capacity']} of capacity",
        f"- Refusal latency ms: {verdict['refusal_latency_ms']}",
        f"- Accepted latency ms: {verdict['accepted_latency_ms']}",
        f"- Gateway peak queue {gw['peak_waiting']} (max {args.max_queue}); backend peak running "
        f"{backend.get('peak_running', 'not observable')}",
        "",
        "| Check | Pass |",
        "|---|---|",
        *[f"| {k} | {'yes' if v else '**no**'} |" for k, v in verdict["checks"].items()],
        "",
        f"**{'PASSED' if verdict['passed'] else 'FAILED'}**",
    ]
    (out / "summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print("\n".join(lines))
    return 0 if verdict["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
