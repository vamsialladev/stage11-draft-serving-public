"""Run an arm through Stage 9's app path and record every investigation (M2; D-005).

    # quality: Stage 9's whole scripted case, one at a time (also the base-rate test: targets.yaml, load_profiles.base)
    python -m bench.driver sequential --runtime mock --dataset s9v1 --split dev --cases DV-001,DV-002
    # load: Poisson arrivals from a targets.yaml profile, K workers (each a Stage 9 worker with its own database)
    python -m bench.driver load --runtime mock --dataset s9v1 --split dev --profile burst_10x_base --workers 1
    # capacity: closed loop at each concurrency step until the provider first refuses (429)
    python -m bench.driver sweep --runtime mock --dataset s9v1 --split dev

Run with `vendor/stage9/.venv/Scripts/python.exe`. Results: `results/<mock|live>/<run-id>/`, written once.

Refusals, before anything runs:
- live needs `--confirm-paid`, a `--run-limit-usd` the owner approved, and preflight `api-live` READY;
- the sealed split runs only live, and only with arm A frozen, the Stage 9 pin check passing and a clean tree;
- `--simulated-delay` and `--time-scale` are for mock runs only, and label the run SIMULATED.
"""

from __future__ import annotations

import argparse
import contextlib
import json
import math
import multiprocessing
import os
import queue
import random
import subprocess
import sys
import tempfile
import threading
import time
import traceback
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from s11.paths import RESULTS, ROOT, use_stage9

use_stage9()

from benchmarks.intake import read_split  # noqa: E402
from dotenv import load_dotenv  # noqa: E402
from evaluations.run import read_labels  # noqa: E402
from evaluations.world import make_world, seed_template  # noqa: E402

from bench import profiles  # noqa: E402
from bench.report import write_report  # noqa: E402
from s11 import datasets, freeze, preflight, runtime  # noqa: E402
from s11.journey import Attempt, TimedJourney  # noqa: E402
from s11.timing import Recorder, installed, utc_ms  # noqa: E402

SYNTHETIC = "SYNTHETIC data, simulated engagement. Scripted agent, simulated member and supervisor."
ARMS = {"a": "a_api", "b": "b_rules", "c": "c_selfhost"}  # the arm flag -> its folder and freeze


class Refused(Exception):
    pass


def _git(*args: str, cwd: Path = ROOT) -> str:
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, check=True).stdout.strip()


def _pin_ok() -> bool:
    import importlib.util

    spec = importlib.util.spec_from_file_location("check_stage9_pin", ROOT / "scripts" / "check_stage9_pin.py")
    module = importlib.util.module_from_spec(spec)  # type: ignore[arg-type]
    spec.loader.exec_module(module)  # type: ignore[union-attr]
    return bool(module.check(module.CLONE)["ok"])


def guard(args: argparse.Namespace) -> None:
    live = args.runtime == runtime.LIVE
    if live:
        if not args.confirm_paid:
            raise Refused("a live run spends money: it needs --confirm-paid (after the owner's go)")
        if not args.run_limit_usd or args.run_limit_usd <= 0:
            raise Refused("a live run needs --run-limit-usd, the limit the owner approved for it")
        if args.simulated_delay or args.time_scale != 1.0:
            raise Refused("--simulated-delay and --time-scale are for mock runs only")
        profile = "armc-live" if args.arm == "c" else "api-live"  # arm C never needs an Anthropic key
        lines, ready = preflight.check(profile, preflight.merged(os.environ, preflight.ENV_FILE))
        problems = preflight.env_file_problems(preflight.ENV_FILE)
        if not ready or problems:
            raise Refused(f"preflight {profile} is NOT READY:\n  " + "\n  ".join(lines + problems))
        load_dotenv(preflight.ENV_FILE, override=False)  # values are never printed
    if args.dataset == "sealed":
        if not live:
            raise Refused("the sealed split runs only live, with a frozen arm (M1.5 rules)")
        changed = freeze.differences(ARMS[args.arm])
        if changed:
            raise Refused(f"arm {ARMS[args.arm]} isn't frozen or changed since its freeze: {changed[:5]}")
        if not _pin_ok():
            raise Refused("the Stage 9 pin check fails: python -I scripts/check_stage9_pin.py")
        if freeze.tree_dirty():
            raise Refused("the working tree isn't clean (results excepted): commit first")


def _items(ds: datasets.Dataset, split: str, cases: str) -> list[Any]:
    if split not in ds.splits:
        raise Refused(f"{ds.name} has splits {ds.splits}, not {split!r}")
    items = read_split(split, ds.dataset_dir)
    wanted = [c.strip() for c in cases.split(",") if c.strip()]
    if wanted:
        by_id = {i.case_id: i for i in items}
        missing = [c for c in wanted if c not in by_id]
        if missing:
            raise Refused(f"unknown cases: {missing}")
        items = [by_id[c] for c in wanted]
    return items


def _wording_ids(ds: datasets.Dataset, split: str) -> frozenset[str]:
    if ds.name != "sealed" or split != "heldout":
        return frozenset()
    sample = json.loads((ROOT / "eval" / "sealed" / "wording_sample.json").read_text(encoding="utf-8"))
    return frozenset(sample["case_ids"])


def _run_dir(kind: str, run_id: str) -> Path:
    folder = RESULTS / kind / run_id
    if folder.exists() and any(folder.iterdir()):
        raise Refused(f"{folder} already exists: results are written once; use a new --run-id")
    return folder


def _write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    with path.open("w", encoding="utf-8", newline="\n") as out:
        for row in rows:
            out.write(json.dumps(row, sort_keys=True) + "\n")


def _manifest(args: argparse.Namespace, shared: runtime.SharedRuntime, ds: datasets.Dataset, **extra: Any) -> dict:
    simulated = bool(args.simulated_delay) or args.time_scale != 1.0
    return {
        "run_id": args.run_id,
        "arm": args.arm.upper(),
        "kind": shared.kind,
        "runtime": shared.label,
        "path": "Stage 9 app path (D-005): queue, worker, rules engine, tool loop with validation, breaker on",
        "label": SYNTHETIC + (" SIMULATED delay or compressed time: not a latency result." if simulated else ""),
        "simulated": simulated,
        "simulated_delay_median_s": args.simulated_delay,
        "time_scale": args.time_scale,
        "dataset": ds.name,
        "split": args.split,
        "stage9_commit": _git("rev-parse", "HEAD", cwd=ROOT / "vendor" / "stage9"),
        "stage11_commit": _git("rev-parse", "HEAD"),
        "stage11_tree_clean": not freeze.tree_dirty(),
        "arm_frozen": not freeze.differences(ARMS[args.arm]),
        "percentile_method": "nearest_rank",
        "keeps_ai_text": bool(getattr(args, "keep_text", False)),
        **extra,
    }


# ---------------------------------------------------------------- sequential (quality)


PROBE_CALLS = 30


def machine_probe(template: Path, folder: Path, seed_dir: Path) -> dict[str, float | None]:
    """How fast this machine is right now: the same 30 member reads against a throwaway copy of the mock customer
    API, before and after every run. Retrieval in this benchmark is the mock API on this laptop, and its speed moved by
    about 40% between minutes in a controlled check (docs/verification-log.md, M2), so every run records it."""
    from s11.stats import nearest_rank

    world = make_world(template, folder)
    try:
        systems = world.systems()
        members = []
        with (seed_dir / "members.jsonl").open(encoding="utf-8") as rows:
            for line in rows:
                members.append(json.loads(line)["member_number"])
                if len(members) == PROBE_CALLS:
                    break
        times = []
        for number in members:
            start = time.perf_counter()
            systems.get_member(number)
            times.append((time.perf_counter() - start) * 1000)
    finally:
        world.close()
    return {
        "calls": len(times),
        "p50_ms": round(nearest_rank(times, 0.5) or 0, 1),
        "p95_ms": round(nearest_rank(times, 0.95) or 0, 1),
    }


def run_sequential(args: argparse.Namespace) -> Path:
    ds = datasets.prepare(args.dataset)
    items = _items(ds, args.split, args.cases)
    labels = read_labels(args.split, ds.dataset_dir)
    shared = runtime.build(args.runtime, args.run_id, args.run_limit_usd or 0.0, args.simulated_delay, arm=args.arm)
    folder = _run_dir(shared.kind, args.run_id)
    attempts: list[Attempt] = []
    wording: list[dict[str, Any]] = []
    results: list[Any] = []
    started_utc = utc_ms()
    with tempfile.TemporaryDirectory(prefix="s11-", ignore_cleanup_errors=True) as tmp:
        template = seed_template(ds.seed_dir, Path(tmp))
        probe = {"before": machine_probe(template, Path(tmp) / "probe-before", ds.seed_dir)}
        world = make_world(template, Path(tmp) / "run")
        try:
            with installed(), world.sessions() as s:
                recorder = Recorder()
                epoch = recorder.clock()
                journey = TimedJourney(
                    world, s, shared, recorder, epoch, attempts, _wording_ids(ds, args.split), wording,
                    keep_text=args.keep_text,
                )  # fmt: skip
                try:
                    for number, item in enumerate(items, 1):
                        results.append(journey.run_case(item, labels[item.case_id], args.run_number, shared.kind))
                        if results[-1].interrupted or (shared.budget and shared.budget.stopped):
                            break
                        if number % 10 == 0:
                            print(f"  {number}/{len(items)} cases", flush=True)
                finally:
                    journey.close()
        finally:
            world.close()
        probe["after"] = machine_probe(template, Path(tmp) / "probe-after", ds.seed_dir)
    folder.mkdir(parents=True, exist_ok=True)
    _write_jsonl(folder / "results.jsonl", [asdict(r) for r in results])
    _write_jsonl(folder / "attempts.jsonl", [asdict(a) for a in attempts])
    if wording:
        _write_jsonl(folder / "wording_drafts.jsonl", wording)
    manifest = _manifest(
        args,
        shared,
        ds,
        mode="sequential",
        profile="base (sequential: about 0.02 requests in flight at the base rate, targets.yaml)",
        run_number=args.run_number,
        machine_probe=probe,
        planned_cases=len(items),
        cases=len(results),
        interrupted=len(results) < len(items),
        spend_usd=round(shared.budget.run, 6) if shared.budget else 0.0,
        model_calls_billed=shared.budget.calls if shared.budget else 0,
        cap_warning=bool(shared.budget and shared.budget.warned),
        started_at_utc=started_utc,
        finished_at_utc=utc_ms(),
    )
    (folder / "manifest.json").write_text(json.dumps(manifest, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    write_report(folder, labels)
    return folder


# ---------------------------------------------------------------- load and sweep (latency and capacity)
#
# Each worker is its own OS process, as each Stage 9 worker is, with its own databases, provider and circuit breaker.
# Threads measured the harness instead: the mock customer API runs in process and is CPU-bound, so threads queued on
# Python's interpreter lock and retrieval time grew with concurrency (docs/verification-log.md, M2). Processes share
# only the run's spend budget (shared memory) and the clock: `perf_counter` is system-wide on Windows (QPC) and Linux
# (CLOCK_MONOTONIC), and each worker reports how far its clock read from the parent's at release, so a skew shows.

MAX_SKEW_MS = 50.0


def harness_worker_limit() -> int:
    """More busy worker processes than this, and the machine, not the path, is what's measured."""
    return max(1, (os.cpu_count() or 2) - 2)


def _worker_main(
    index: int,
    cfg: dict[str, Any],
    budget: Any,
    template: str,
    root: str,
    n_worlds: int,
    jobs: Any,
    results: Any,
    ready: Any,
    epoch: Any,
    stop: Any,
) -> None:
    """Runs in a worker process. Builds its worlds, waits for the start, then takes requests until told to stop."""
    out: dict[str, Any] = {"index": index, "requests": [], "attempts": [], "error": None, "release_skew_ms": None}
    stack = contextlib.ExitStack()
    try:
        ds = datasets.prepare(cfg["dataset"])
        by_id = {i.case_id: i for i in read_split(cfg["split"], ds.dataset_dir)}
        shared = runtime.build(
            cfg["runtime"],
            cfg["run_id"],
            cfg["run_limit_usd"],
            cfg["simulated_delay"],
            budget=budget,
            delay_seed=11 + index,
            arm=cfg.get("arm", "a"),
        )
        stack.enter_context(installed())
        recorder = Recorder()
        attempts: list[Attempt] = []
        journeys = []
        for w in range(n_worlds):
            world = make_world(Path(template), Path(root) / f"w{index}-{w}")
            stack.callback(world.close)
            s = stack.enter_context(world.sessions())
            journeys.append(TimedJourney(world, s, shared, recorder, 0.0, attempts))
            stack.callback(journeys[-1].close)
        ready[0].wait()  # every worker has built its worlds
        ready[1].wait()  # the parent has set the clock
        out["release_skew_ms"] = round((time.perf_counter() - epoch.value) * 1000, 2)
        for j in journeys:
            j.epoch = epoch.value
        seen: dict[str, int] = {}
        while not stop.is_set():
            try:
                job = jobs.get(timeout=0.2)
            except queue.Empty:
                continue
            if job is None:
                break
            number, case_id, arrival = job
            item = by_id[case_id]
            arrival = arrival if arrival is not None else recorder.clock()  # closed loop: arrives when taken
            taken = recorder.clock()
            k = seen.get(case_id, 0)
            seen[case_id] = k + 1
            if k >= len(journeys):
                raise RuntimeError("more repeats of one case than this worker has worlds (a driver bug)")
            intake = journeys[k].investigate_only(item, arrival)
            out["requests"].append(
                {
                    "request": number,
                    "dataset_case": case_id,
                    "worker": index,
                    "arrival_ms": round((arrival - epoch.value) * 1000, 1),
                    "taken_ms": round((taken - epoch.value) * 1000, 1),
                    "intake_ms": round(intake * 1000, 1),
                }
            )
            if budget is not None and budget.stopped:
                stop.set()
    except BaseException as exc:  # noqa: BLE001  (reported by the parent)
        out["error"] = f"{type(exc).__name__}: {str(exc)[:200]}"
        out["traceback"] = traceback.format_exc(limit=12)[-3000:]  # file and line, for diagnosis
        stop.set()
        for barrier in ready:
            with contextlib.suppress(Exception):
                barrier.abort()
    finally:
        out["attempts"] = [asdict(a) for a in attempts] if "attempts" in locals() else []
        with contextlib.suppress(Exception):
            stack.close()
        results.put(out)


def _drive(
    shared: runtime.SharedRuntime,
    cfg: dict[str, Any],
    ds: datasets.Dataset,
    items: list[Any],
    workers: int,
    arrivals: tuple[float, ...] | None,
    requests: int,
    time_scale: float,
    seed: int,
) -> dict[str, Any]:
    ctx = multiprocessing.get_context("spawn")
    order = items[:]
    random.Random(seed).shuffle(order)
    planned = [(n, order[n % len(order)].case_id) for n in range(requests)]
    worlds = math.ceil(requests / len(order))  # each world can take each case once
    jobs, results, stop = ctx.Queue(), ctx.Queue(), ctx.Event()
    epoch = ctx.Value("d", 0.0)
    ready = (ctx.Barrier(workers + 1), ctx.Barrier(workers + 1))  # built, then released
    outs: list[dict[str, Any]] = []
    with tempfile.TemporaryDirectory(prefix="s11-load-", ignore_cleanup_errors=True) as tmp:
        template = seed_template(ds.seed_dir, Path(tmp))
        probe = {"before": machine_probe(template, Path(tmp) / "probe-before", ds.seed_dir)}
        pool = [
            ctx.Process(
                target=_worker_main,
                args=(i, cfg, shared.budget, str(template), tmp, worlds, jobs, results, ready, epoch, stop),
                name=f"s11-worker-{i}",
            )
            for i in range(workers)
        ]
        for p in pool:
            p.start()
        try:
            ready[0].wait(timeout=1800)  # every worker has built its worlds
            epoch.value = time.perf_counter()  # the run's clock starts here, before any worker is released
            ready[1].wait(timeout=60)
        except threading.BrokenBarrierError:
            stop.set()  # a worker failed while building its worlds
        if not stop.is_set():
            if arrivals is None:  # closed loop: everything is waiting at the start
                for n, case_id in planned:
                    jobs.put((n, case_id, None))
            else:
                for (n, case_id), offset in zip(planned, arrivals, strict=True):
                    due = epoch.value + offset / time_scale
                    while not stop.is_set() and time.perf_counter() < due:
                        time.sleep(min(0.05, max(due - time.perf_counter(), 0)))
                    if stop.is_set():
                        break
                    jobs.put((n, case_id, time.perf_counter()))
        for _ in pool:
            jobs.put(None)
        for _ in pool:  # read before join: a full queue would block a child's exit
            outs.append(results.get(timeout=3600))
        for p in pool:
            p.join(timeout=120)
        probe["after"] = machine_probe(template, Path(tmp) / "probe-after", ds.seed_dir)
    errors = [f"worker-{o['index']}: {o['error']}" for o in outs if o["error"]]
    skews = [o["release_skew_ms"] for o in outs if o["release_skew_ms"] is not None]
    if skews and max(abs(s) for s in skews) > MAX_SKEW_MS:
        errors.append(f"clock skew between processes up to {max(abs(s) for s in skews)} ms: timings not comparable")
    return {
        "requests": sorted((r for o in outs for r in o["requests"]), key=lambda r: r["request"]),
        "attempts": [a for o in outs for a in o["attempts"]],
        "errors": errors,
        "planned": requests,
        "worlds_per_worker": worlds,
        "release_skew_ms": skews,
        "machine_probe": probe,
        "tracebacks": [o.get("traceback") for o in outs if o.get("traceback")],
    }


def _cfg(args: argparse.Namespace) -> dict[str, Any]:
    return {
        "dataset": args.dataset,
        "split": args.split,
        "runtime": args.runtime,
        "run_id": args.run_id,
        "run_limit_usd": args.run_limit_usd or 0.0,
        "simulated_delay": args.simulated_delay,
        "arm": args.arm,
    }


def run_load(args: argparse.Namespace) -> Path:
    ds = datasets.prepare(args.dataset)
    items = _items(ds, args.split, args.cases)
    labels = read_labels(args.split, ds.dataset_dir)
    shared = runtime.build(args.runtime, args.run_id, args.run_limit_usd or 0.0, args.simulated_delay, arm=args.arm)
    folder = _run_dir(shared.kind, args.run_id)
    schedule = profiles.open_schedule(args.profile, args.repetition)
    arrivals = schedule.arrivals_s[: args.max_requests] if args.max_requests else schedule.arrivals_s
    started_utc = utc_ms()
    if args.workers > harness_worker_limit():
        raise Refused(f"--workers above {harness_worker_limit()} would measure this machine, not the path")
    done = _drive(shared, _cfg(args), ds, items, args.workers, arrivals, len(arrivals), args.time_scale, schedule.seed)
    folder.mkdir(parents=True, exist_ok=True)
    _write_jsonl(folder / "requests.jsonl", done["requests"])
    _write_jsonl(folder / "attempts.jsonl", done["attempts"])
    manifest = _manifest(
        args,
        shared,
        ds,
        mode="load",
        profile=args.profile,
        schedule={k: v for k, v in asdict(schedule).items() if k != "arrivals_s"},
        arrivals=len(arrivals),
        workers=args.workers,
        worlds_per_worker=done["worlds_per_worker"],
        release_skew_ms=done["release_skew_ms"],
        machine_probe=done["machine_probe"],
        worker_tracebacks=done["tracebacks"],
        requests_sent=len(done["requests"]),
        errors=done["errors"],
        interrupted=len(done["requests"]) < len(arrivals) or bool(done["errors"]),
        spend_usd=round(shared.budget.run, 6) if shared.budget else 0.0,
        model_calls_billed=shared.budget.calls if shared.budget else 0,
        cap_warning=bool(shared.budget and shared.budget.warned),
        how="Each worker is one Stage 9 worker with its own databases; the driver's queue is the job queue. "
        "Investigation only (the agent's wait); quality comes from the sequential runs.",
        started_at_utc=started_utc,
        finished_at_utc=utc_ms(),
    )
    (folder / "manifest.json").write_text(json.dumps(manifest, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    write_report(folder, labels)
    return folder


def _rate_limited(attempts: list[dict[str, Any]]) -> bool:
    return any(
        "RateLimit" in (t.get("error") or "") or "status_429" in (t.get("error") or "")
        for a in attempts
        for t in a["turns"]
    )


HARNESS_BOUND_RATIO = 1.5


def retrieval_ms_per_call(attempts: list[dict[str, Any]]) -> float | None:
    """Median time of one customer-system read across a step: the harness's own load gauge. The reads are the same
    kinds at every step, so if one read gets slower as concurrency rises, the machine is what's being measured."""
    from s11.stats import nearest_rank

    per_call = [v["ms"] / v["n"] for a in attempts for name, v in a["calls"].items() if name.startswith("retrieval:")]
    value = nearest_rank(per_call, 0.5)
    return None if value is None else round(value, 1)


def run_sweep(args: argparse.Namespace) -> Path:
    ds = datasets.prepare(args.dataset)
    items = _items(ds, args.split, args.cases)
    labels = read_labels(args.split, ds.dataset_dir)
    shared = runtime.build(args.runtime, args.run_id, args.run_limit_usd or 0.0, args.simulated_delay, arm=args.arm)
    folder = _run_dir(shared.kind, args.run_id)
    limit = harness_worker_limit()
    wanted = [s for s in profiles.sweep_steps() if not args.max_concurrency or s <= args.max_concurrency]
    steps = [s for s in wanted if s <= limit]
    not_run = [s for s in wanted if s > limit]
    started_utc = utc_ms()
    requests, attempts, step_rows = [], [], []
    stopped_because = "all steps ran"
    baseline: float | None = None
    for step in steps:
        n = max(args.min_requests, args.per_worker * step)
        done = _drive(shared, _cfg(args), ds, items, step, None, n, 1.0, 11_900 + step)
        for r in done["requests"]:
            r["step"] = step
        for a in done["attempts"]:
            a["meta"] = {**a.get("meta", {}), "step": step}
        requests += done["requests"]
        attempts += done["attempts"]
        step_rows.append(
            {
                "concurrency": step,
                "planned": n,
                "sent": len(done["requests"]),
                "errors": done["errors"],
                "release_skew_ms": done["release_skew_ms"],
                "machine_probe": done["machine_probe"],
                "worker_tracebacks": done["tracebacks"],
                "retrieval_ms_per_call_p50": retrieval_ms_per_call(done["attempts"]),
            }
        )
        gauge = step_rows[-1]["retrieval_ms_per_call_p50"]
        baseline = baseline if baseline is not None else gauge
        harness_bound = bool(gauge and baseline and gauge > HARNESS_BOUND_RATIO * baseline)
        step_rows[-1]["harness_bound"] = harness_bound
        if done["errors"]:
            stopped_because = f"worker error at concurrency {step}"
            break
        if shared.budget and shared.budget.stopped:
            stopped_because = f"spend limit at concurrency {step}"
            break
        if _rate_limited(done["attempts"]):
            stopped_because = f"first provider rate limit at concurrency {step}"
            break
        if harness_bound:
            stopped_because = (
                f"harness-bound at concurrency {step}: one customer-system read took {gauge} ms against {baseline} ms "
                f"at the first step (over {HARNESS_BOUND_RATIO}x), so this machine, not the path, is being measured"
            )
            break
    folder.mkdir(parents=True, exist_ok=True)
    _write_jsonl(folder / "requests.jsonl", requests)
    _write_jsonl(folder / "attempts.jsonl", attempts)
    manifest = _manifest(
        args,
        shared,
        ds,
        mode="sweep",
        profile="capacity_sweep",
        steps=step_rows,
        steps_not_run=not_run,
        harness_worker_limit=limit,
        harness_note="steps above the limit aren't run: with more busy worker processes than cores, the machine is "
        "what's measured (the mock customer API is CPU-bound)",
        stopped_because=stopped_because,
        interrupted=stopped_because.startswith(("worker error", "spend limit")),
        spend_usd=round(shared.budget.run, 6) if shared.budget else 0.0,
        model_calls_billed=shared.budget.calls if shared.budget else 0,
        cap_warning=bool(shared.budget and shared.budget.warned),
        started_at_utc=started_utc,
        finished_at_utc=utc_ms(),
    )
    (folder / "manifest.json").write_text(json.dumps(manifest, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    write_report(folder, labels)
    return folder


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m bench.driver")
    sub = parser.add_subparsers(dest="mode", required=True)
    for name in ("sequential", "load", "sweep"):
        p = sub.add_parser(name)
        p.add_argument("--runtime", choices=(runtime.MOCK, runtime.LIVE), required=True)
        p.add_argument("--arm", choices=sorted(ARMS), default="a")
        p.add_argument("--dataset", choices=("s9v1", "sealed"), required=True)
        p.add_argument("--split", required=True)
        p.add_argument("--cases", default="")
        p.add_argument("--run-id", default="")
        p.add_argument("--run-limit-usd", type=float)
        p.add_argument("--confirm-paid", action="store_true")
        p.add_argument("--simulated-delay", type=float, help="mock only: median seconds per model call")
        p.add_argument("--time-scale", type=float, default=1.0, help="mock only: arrivals come this many times faster")
        if name == "sequential":
            p.add_argument("--run-number", type=int, default=1)
            p.add_argument(
                "--keep-text",
                action="store_true",
                help="diagnostic: keep each attempt's AI text fields and step names in attempts.jsonl (synthetic)",
            )
        if name == "load":
            p.add_argument("--profile", required=True, choices=("burst_10x_base", "group_100_properties"))
            p.add_argument("--repetition", type=int, default=1)
            p.add_argument("--workers", type=int, default=1)
            p.add_argument("--max-requests", type=int, default=0)
        if name == "sweep":
            p.add_argument("--max-concurrency", type=int, default=0)
            p.add_argument("--per-worker", type=int, default=3)
            p.add_argument("--min-requests", type=int, default=10)
    args = parser.parse_args(argv)
    if not args.run_id:
        stamp = datetime.now(UTC).strftime("%Y%m%d-%H%M%S")
        args.run_id = f"{args.arm}-{args.mode}-{args.dataset}-{args.split}-{stamp}"
    try:
        guard(args)
        folder = {"sequential": run_sequential, "load": run_load, "sweep": run_sweep}[args.mode](args)
    except (Refused, runtime.RunRefused, datasets.DataMismatch) as refused:
        print(f"REFUSED: {refused}")
        return 2
    shown = folder.relative_to(ROOT) if folder.is_relative_to(ROOT) else folder
    print(f"wrote {shown}")
    print((folder / "summary.md").read_text(encoding="utf-8").split("\n## ")[0])
    return 0


if __name__ == "__main__":
    sys.exit(main())
