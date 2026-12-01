"""M6 GPU sessions on RunPod: one Secure Cloud vLLM pod within the owner's cap, watched, torn down with proof.

    vendor/stage9/.venv/Scripts/python.exe scripts/m6_pod.py estimate --hours 2
    vendor/stage9/.venv/Scripts/python.exe scripts/m6_pod.py up --config 1 --max-hours 2.5 --session m6-c1-s1
    vendor/stage9/.venv/Scripts/python.exe scripts/m6_pod.py wait-ready --session m6-c1-s1
    vendor/stage9/.venv/Scripts/python.exe scripts/m6_pod.py down --session m6-c1-s1
    vendor/stage9/.venv/Scripts/python.exe scripts/m6_pod.py proof
    # D-017, when the container keeps restarting: the same flags behind a wrapper that serves vLLM's own log back
    vendor/stage9/.venv/Scripts/python.exe scripts/m6_pod.py up --config 1 --max-hours 0.3 --session m6-diag-1 --diag
    vendor/stage9/.venv/Scripts/python.exe scripts/m6_pod.py diag-wait --session m6-diag-1
    # D-021, the one faster-GPU experiment: its own GPU list and an $8 cap across its sessions
    vendor/stage9/.venv/Scripts/python.exe scripts/m6_pod.py up --config 2 --gpu "NVIDIA L40S" --max-hours 6.5 \\
        --session m6x-l40s-s1 --exp-prefix m6x- --exp-cap-usd 8

Rules (owner, 2026-11-27/28): RunPod only, **Secure Cloud**, GPU cap $25 (`S11_GPU_CAP_USD`, at most 25), prepaid
balance with Auto-Pay off, every pod and volume deleted at the end. Keys come from `.env` and are passed to
`runpodctl` through the environment or its `--env` JSON; **runpodctl's raw output is never printed or stored**
(a pod's JSON can carry its environment), only the fields in `SAFE_FIELDS`.

`up` refuses unless: the preflight `gpu-runpod` is READY; GPU spend so far + price x max hours is within the cap; no
other Stage 11 pod exists. It then starts a detached watchdog that deletes the pod at the deadline whatever happens.
Every session writes `results/gpu/<session>.json` and, at `down`, a `gpu` row in the spend ledger (hours x the
listed price: an estimate; RunPod's billing page is the record).
"""

from __future__ import annotations

import argparse
import json
import math
import os
import subprocess
import sys
import time
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import m6_diag  # noqa: E402

from s11 import preflight  # noqa: E402
from s11.spend import LEDGER, read_entries  # noqa: E402

RUNPODCTL = ROOT / "tools" / "runpodctl-v3.1.1" / "bin" / "runpodctl.exe"
GPU_DIR = ROOT / "results" / "gpu"
NAME_PREFIX = "s11-vllm-"

# pinned in D-013 (read 2026-11-28 from Docker Hub and Hugging Face)
IMAGE = "vllm/vllm-openai@sha256:20fdb089454afbb324efa4110a2c025ff7b27cc1a086e07aa580b18df8ad1ce1"  # tag v0.34.0
MODEL = "Qwen/Qwen3-8B"
REVISION = "b968826d9c46dd6066d109eabc6255188de91218"
GPU_ID = "NVIDIA L4"
# D-021: the one faster-GPU experiment may use these, in this order (ids from `runpodctl gpu list`, 2026-11-29)
GPU_IDS = ("NVIDIA L4", "NVIDIA L40S", "NVIDIA A100-SXM4-80GB", "NVIDIA A100 80GB PCIe")
PORT = 8000
CONTAINER_DISK_GB = 60  # image ~10 GB + weights ~16.4 GB + room; no pod volume, no network volume
SAFE_FIELDS = ("id", "name", "desiredStatus", "costPerHr", "cloudType", "gpuCount", "imageName", "machineId")


class Refused(Exception):
    pass


# ---------- pure parts (unit-tested) ----------


def gpu_spent(entries: list[dict[str, Any]]) -> float:
    return round(sum(float(e["cost_usd"]) for e in entries if e.get("kind") == "gpu"), 6)


def check_cap(spent: float, price_per_h: float, max_hours: float, cap: float) -> float:
    """The worst case of this session; refuses past the cap or the owner's $25."""
    if not 0 < cap <= 25.0:
        raise Refused(f"GPU cap {cap} isn't within the owner's $25")
    if price_per_h <= 0 or max_hours <= 0:
        raise Refused("a session needs a positive price and a positive maximum length")
    worst = round(price_per_h * max_hours, 4)
    if spent + worst > cap:
        raise Refused(f"GPU spent ${spent:.4f} + this session's worst case ${worst:.4f} > cap ${cap:.2f}")
    return worst


def experiment_spent(entries: list[dict[str, Any]], prefix: str) -> float:
    return round(sum(float(e["cost_usd"]) for e in entries
                     if e.get("kind") == "gpu" and str(e.get("run_id", "")).startswith(prefix)), 6)  # fmt: skip


def check_experiment_cap(spent: float, worst: float, cap: float) -> None:
    """D-021: an experiment's own cap, on top of the M6 cap (its sessions share a run-id prefix)."""
    if cap <= 0:
        raise Refused("an experiment cap must be positive")
    if spent + worst > cap:
        raise Refused(f"experiment spent ${spent:.4f} + this session's worst case ${worst:.4f} > its cap ${cap:.2f}")


def session_cost(price_per_h: float, started_utc: str, ended_utc: str) -> float:
    """Per-second billing, rounded up to the cent's hundredth: an estimate; RunPod's billing page is the record."""
    seconds = (datetime.fromisoformat(ended_utc) - datetime.fromisoformat(started_utc)).total_seconds()
    return math.ceil(max(seconds, 0.0) * price_per_h / 3600 * 10_000) / 10_000


def server_args(server_flags: str) -> str:
    # the image's entrypoint is `vllm serve`, whose model is positional (read from the image config, 2026-11-29)
    return f"{MODEL} --revision {REVISION} --served-model-name {MODEL} --port {PORT} {server_flags}".strip()


MIN_CUDA = "13.0"  # the pinned image is CUDA 13.0.2 (NVIDIA_REQUIRE_CUDA cuda>=13.0): an older host driver can't run it


def crash_looping(uptimes: list[int]) -> bool:
    """True once the container's uptime has gone back down twice: it is restarting, not loading."""
    from itertools import pairwise

    return sum(1 for a, b in pairwise(uptimes) if b < a) >= 2


def create_command(config: str, server_flags: str, session: str, gpu_id: str = GPU_ID) -> list[str]:
    """The key isn't in the command line: `--env` is filled from .env at call time (see `_create`)."""
    if gpu_id not in GPU_IDS:
        raise Refused(f"{gpu_id} isn't one of the GPUs a decision record allows ({GPU_IDS})")
    return [
        str(RUNPODCTL), "pod", "create",
        "--name", f"{NAME_PREFIX}{session}",
        "--cloud-type", "SECURE",
        "--compute-type", "GPU",
        "--gpu-id", gpu_id,
        "--gpu-count", "1",
        "--min-cuda-version", MIN_CUDA,
        "--image", IMAGE,
        "--container-disk-in-gb", str(CONTAINER_DISK_GB),
        "--ports", f"{PORT}/http",
        "--ssh=false",
        "--docker-args", server_args(server_flags),
        "--wait-for", "running",
        "--wait-timeout", "20m",
        "-o", "json",
    ]  # fmt: skip


def safe(pod: dict[str, Any]) -> dict[str, Any]:
    return {k: pod[k] for k in SAFE_FIELDS if k in pod}


def find_price(gpus: Any, gpu_id: str = GPU_ID) -> float:
    """Secure Cloud price per hour for one GPU, from `runpodctl gpu list -o json`; refuses if it can't tell."""
    items = gpus if isinstance(gpus, list) else gpus.get("gpus") or gpus.get("data") or []
    for g in items:
        if gpu_id in (g.get("id"), g.get("gpuId"), g.get("displayName")):
            if g.get("secureCloud") is False:
                raise Refused(f"{gpu_id} isn't offered on Secure Cloud right now")
            # runpodctl v3.1.1 names it securePricePerHr (read 2026-11-29); the others are older spellings
            for key in ("securePricePerHr", "securePrice", "secureCloudPrice"):
                value = g.get(key)
                if isinstance(value, int | float) and value > 0:
                    return float(value)
            raise Refused(f"{gpu_id} has no Secure Cloud price in the listing (fields: {sorted(g)})")
    raise Refused(f"{gpu_id} isn't in the GPU listing")


def proxy_url(pod_id: str) -> str:
    return f"https://{pod_id}-{PORT}.proxy.runpod.net"  # the server's root; clients add /v1/...


# ---------- runpodctl, keys from .env, output never printed raw ----------


def _env() -> dict[str, str]:
    values = preflight.merged(os.environ)
    lines, ready = preflight.check("gpu-runpod", values)
    problems = preflight.env_file_problems()
    if not ready or problems:
        raise Refused("preflight gpu-runpod is NOT READY:\n  " + "\n  ".join(lines + problems))
    return values


def _ctl(args: list[str], values: dict[str, str]) -> Any:
    env = {k: v for k, v in os.environ.items() if not k.startswith("RUNPOD_")} | {
        "RUNPOD_API_KEY": values["RUNPOD_API_KEY"]
    }
    done = subprocess.run(args, capture_output=True, text=True, env=env, check=False, timeout=1500)
    if done.returncode != 0:
        # stderr may echo request bodies: report only the exit code and the first line, with secrets masked
        first = (done.stderr or done.stdout or "").strip().splitlines()[:1]
        msg = first[0] if first else ""
        for secret in (values["RUNPOD_API_KEY"], values["S11_VLLM_API_KEY"]):
            msg = msg.replace(secret, "[masked]")
        raise Refused(f"runpodctl {args[1:3]} exit {done.returncode}: {msg[:200]}")
    out = done.stdout.strip()
    return json.loads(out) if out else None


def _pods(values: dict[str, str]) -> list[dict[str, Any]]:
    data = _ctl([str(RUNPODCTL), "pod", "list", "--all", "-o", "json"], values)
    return data if isinstance(data, list) else (data or {}).get("pods", []) if isinstance(data, dict) else []


def _volumes(values: dict[str, str]) -> list[dict[str, Any]]:
    data = _ctl([str(RUNPODCTL), "network-volume", "list", "-o", "json"], values)
    return data if isinstance(data, list) else (data or {}).get("networkVolumes", []) if isinstance(data, dict) else []


def _record(session: str) -> Path:
    return GPU_DIR / f"{session}.json"


def _now() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


def cmd_estimate(args: argparse.Namespace) -> int:
    values = _env()
    price = find_price(_ctl([str(RUNPODCTL), "gpu", "list", "-o", "json"], values), args.gpu)
    spent = gpu_spent(read_entries(LEDGER))
    worst = check_cap(spent, price, args.hours, float(values["S11_GPU_CAP_USD"]))
    print(f"{args.gpu} Secure Cloud ${price:.2f}/h; {args.hours} h = ${worst:.2f}; GPU spent so far ${spent:.4f}")
    return 0


def cmd_up(args: argparse.Namespace) -> int:
    from s11.runtime import selfhost_config

    values = _env()
    if _record(args.session).exists():
        raise Refused(f"{_record(args.session)} exists: sessions are written once")
    ours = [p for p in _pods(values) if str(p.get("name", "")).startswith(NAME_PREFIX)]
    if ours:
        raise Refused(f"a Stage 11 pod already exists ({[safe(p) for p in ours]}): tear it down first")
    gpu_id = getattr(args, "gpu", GPU_ID)
    price = find_price(_ctl([str(RUNPODCTL), "gpu", "list", "-o", "json"], values), gpu_id)
    entries = read_entries(LEDGER)
    worst = check_cap(gpu_spent(entries), price, args.max_hours, float(values["S11_GPU_CAP_USD"]))
    if getattr(args, "exp_prefix", None):
        if not args.session.startswith(args.exp_prefix):
            raise Refused(f"session {args.session} doesn't carry the experiment prefix {args.exp_prefix}")
        check_experiment_cap(experiment_spent(entries, args.exp_prefix), worst, args.exp_cap_usd)
    config = selfhost_config(args.config)
    command = create_command(args.config, config["server_flags"], args.session, gpu_id)
    at = command.index("--docker-args")
    if getattr(
        args, "diag", False
    ):  # D-017: a bash wrapper in place of `vllm serve`, the same flags, the log served back to us
        env = m6_diag.pod_env(MODEL, REVISION, config["server_flags"], values["S11_VLLM_API_KEY"])
        command[at + 1] = m6_diag.docker_args()
    else:
        env = {"VLLM_API_KEY": values["S11_VLLM_API_KEY"]}
    command[at:at] = ["--env", json.dumps(env)]
    started = _now()
    GPU_DIR.mkdir(parents=True, exist_ok=True)
    record: dict[str, Any] = {
        "session": args.session, "config": args.config, "image": IMAGE, "model": MODEL, "revision": REVISION,
        "gpu": gpu_id, "cloud_type_requested": "SECURE", "price_per_h_listed": price, "max_hours": args.max_hours,
        "worst_case_usd": worst, "create_started_utc": started, "pod": None, "ended_utc": None,
        "mode": "diag" if getattr(args, "diag", False) else "serve",
    }  # fmt: skip
    _record(args.session).write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    try:
        pod = _ctl(command, values)
    except Refused:
        # a create can fail after the pod exists (e.g. the wait timed out): find and delete it
        for p in _pods(values):
            if p.get("name") == f"{NAME_PREFIX}{args.session}":
                _ctl([str(RUNPODCTL), "pod", "delete", p["id"]], values)
                record["pod"] = safe(p)
        record["ended_utc"] = _now()
        record["note"] = "create failed; any pod found was deleted"
        _record(args.session).write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
        _ledger(args.session, price, started, record["ended_utc"], gpu_id)
        raise
    record["pod"] = safe(pod if isinstance(pod, dict) else {})
    cloud = str(record["pod"].get("cloudType", "SECURE")).upper()
    deadline = (datetime.fromisoformat(started) + timedelta(hours=args.max_hours)).isoformat(timespec="seconds")
    record |= {"deadline_utc": deadline, "base_url": proxy_url(record["pod"]["id"])}
    _record(args.session).write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    if cloud != "SECURE":
        cmd_down(argparse.Namespace(session=args.session))
        raise Refused(f"the pod came up as {cloud}, not SECURE: deleted")
    _watchdog(args.session)
    print(f"up {args.session}: pod {record['pod']['id']} ({gpu_id}, SECURE, ${price:.2f}/h), deadline {deadline}")
    print(f"S11_ARMC_BASE_URL={record['base_url']}")
    return 0


def _watchdog(session: str) -> None:
    flags = 0
    if sys.platform == "win32":
        flags = subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.CREATE_BREAKAWAY_FROM_JOB
    log = (GPU_DIR / f"{session}.watchdog.log").open("a", encoding="utf-8")
    command = [sys.executable, str(Path(__file__).resolve()), "watchdog", "--session", session]
    try:
        subprocess.Popen(command, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                         creationflags=flags)  # fmt: skip
    except OSError:  # the job doesn't allow breakaway: still detached, but tied to the job
        subprocess.Popen(command, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                         creationflags=flags & ~getattr(subprocess, "CREATE_BREAKAWAY_FROM_JOB", 0))  # fmt: skip


def cmd_watchdog(args: argparse.Namespace) -> int:
    record = json.loads(_record(args.session).read_text(encoding="utf-8"))
    deadline = datetime.fromisoformat(record["deadline_utc"])
    while datetime.now(UTC) < deadline:
        if json.loads(_record(args.session).read_text(encoding="utf-8")).get("ended_utc"):
            print(f"{_now()} {args.session} already down; watchdog exits")
            return 0
        time.sleep(30)
    print(f"{_now()} deadline reached: tearing {args.session} down")
    return cmd_down(argparse.Namespace(session=args.session))


def cmd_wait_ready(args: argparse.Namespace) -> int:
    import httpx

    values = _env()
    record = json.loads(_record(args.session).read_text(encoding="utf-8"))
    url = record["base_url"] + "/v1/models"
    headers = {"Authorization": f"Bearer {values['S11_VLLM_API_KEY']}"}
    pod_id = record["pod"]["id"]
    uptimes: list[int] = []
    with httpx.Client(timeout=15, trust_env=False) as client:
        for attempt in range(int(args.timeout_s / 15)):
            pod = _ctl([str(RUNPODCTL), "pod", "get", pod_id, "-o", "json"], values) or {}
            uptimes.append(int(pod.get("uptimeSeconds") or 0))
            if crash_looping(uptimes):  # m6-c1-s1 restarted every minute for 25 min before anyone could tell
                record["crash_loop_uptimes_s"] = uptimes[-6:]
                _record(args.session).write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
                print(f"crash loop: the container's uptime reset twice ({uptimes[-6:]}); tear it down")
                return 9
            try:
                r = client.get(url, headers=headers)
                if r.status_code == 200 and MODEL in r.text:
                    record["ready_utc"] = _now()
                    _record(args.session).write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
                    print(f"ready {args.session} at {record['ready_utc']} (attempt {attempt + 1})")
                    unauth = client.get(url)
                    print(f"without the key: HTTP {unauth.status_code} (expected 401)")
                    return 0 if unauth.status_code == 401 else 7
            except httpx.HTTPError:
                pass
            time.sleep(15)
    print(f"not ready after {args.timeout_s} s")
    return 1


def cmd_diag_wait(args: argparse.Namespace) -> int:
    """D-017: poll the diagnostic pod's files, save them redacted, stop once vLLM served or exited."""
    import httpx

    values = _env()
    record = json.loads(_record(args.session).read_text(encoding="utf-8"))
    if record.get("mode") != "diag":
        raise Refused(f"{args.session} isn't a diagnostic session")
    headers = {"Authorization": f"Bearer {values['S11_VLLM_API_KEY']}"}
    secrets = [values["S11_VLLM_API_KEY"], values["RUNPOD_API_KEY"]]
    out_dir = GPU_DIR / args.session
    out_dir.mkdir(parents=True, exist_ok=True)
    pod_id = record["pod"]["id"]
    uptimes: list[int] = []
    got: dict[str, str] = {}
    with httpx.Client(timeout=20, trust_env=False) as client:
        for _ in range(int(args.timeout_s / 20)):
            pod = _ctl([str(RUNPODCTL), "pod", "get", pod_id, "-o", "json"], values) or {}
            uptimes.append(int(pod.get("uptimeSeconds") or 0))
            for name in m6_diag.FILES:
                try:
                    r = client.get(f"{record['base_url']}/{name}", headers=headers)
                except httpx.HTTPError:
                    continue
                if r.status_code == 200 and r.text:
                    got[name] = m6_diag.redact(r.text, secrets)
                    (out_dir / name).write_text(got[name], encoding="utf-8", newline="\n")
            state = m6_diag.phase(got.get("status", ""))
            print(f"{_now()} uptime {uptimes[-1]} s; {got.get('status', 'no answer yet').strip()}")
            smoke_done = "SMOKE_EXIT" in got.get("smoke.txt", "")
            if state == "exited" or (state == "served" and smoke_done) or crash_looping(uptimes):
                break
            time.sleep(20)
    record["diag"] = {"phase": m6_diag.phase(got.get("status", "")), "uptimes_s": uptimes[-8:],
                      "files": sorted(got), "saved_to": str(out_dir.relative_to(ROOT)).replace("\\", "/")}  # fmt: skip
    _record(args.session).write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    for line in m6_diag.error_lines(got.get("vllm.log", "") + "\n" + got.get("vllm.prev.log", "")):
        print("  log:", line[:300])
    if "smoke.txt" in got:
        print("  smoke:", got["smoke.txt"].strip().replace("\n", " | ")[:300])
    state = record["diag"]["phase"]
    return 0 if state == "served" else 10 if state == "exited" else 9 if crash_looping(uptimes) else 1


def _ledger(session: str, price: float, started: str, ended: str, gpu_id: str = GPU_ID) -> float:
    cost = session_cost(price, started, ended)
    row = {"at_utc": ended, "cost_usd": cost, "input_tokens": 0, "kind": "gpu", "model": gpu_id,
           "output_tokens": 0, "run_id": session}  # fmt: skip
    LEDGER.parent.mkdir(parents=True, exist_ok=True)
    with LEDGER.open("a", encoding="utf-8", newline="\n") as out:
        out.write(json.dumps(row, sort_keys=True) + "\n")
    return cost


def cmd_down(args: argparse.Namespace) -> int:
    values = _env()
    record = json.loads(_record(args.session).read_text(encoding="utf-8"))
    if record.get("ended_utc"):
        print(f"{args.session} is already down ({record['ended_utc']})")
        return cmd_proof(args)
    pod_id = (record.get("pod") or {}).get("id")
    for p in _pods(values):  # by id and by name, so nothing of this session survives
        if p.get("id") == pod_id or p.get("name") == f"{NAME_PREFIX}{args.session}":
            _ctl([str(RUNPODCTL), "pod", "delete", p["id"]], values)
    record["ended_utc"] = _now()
    record["estimated_cost_usd"] = _ledger(
        args.session,
        record["price_per_h_listed"],
        record["create_started_utc"],
        record["ended_utc"],
        record.get("gpu", GPU_ID),
    )
    _record(args.session).write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    print(f"down {args.session}: estimated ${record['estimated_cost_usd']:.4f}")
    return cmd_proof(args)


def cmd_proof(_args: argparse.Namespace) -> int:
    values = _env()
    pods, volumes = _pods(values), _volumes(values)
    proof = {"at_utc": _now(), "pods": [safe(p) for p in pods], "network_volumes": len(volumes)}
    GPU_DIR.mkdir(parents=True, exist_ok=True)
    with (GPU_DIR / "teardown-proof.jsonl").open("a", encoding="utf-8", newline="\n") as out:
        out.write(json.dumps(proof, sort_keys=True) + "\n")
    print(f"proof {proof['at_utc']}: {len(pods)} pods, {len(volumes)} network volumes")
    return 0 if not pods and not volumes else 8


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("estimate")
    p.add_argument("--hours", type=float, required=True)
    p.add_argument("--gpu", choices=GPU_IDS, default=GPU_ID)
    p = sub.add_parser("up")
    p.add_argument("--config", choices=("1", "2"), required=True)
    p.add_argument("--max-hours", type=float, required=True)
    p.add_argument("--session", required=True)
    p.add_argument("--diag", action="store_true", help="self-diagnosing pod (D-017): serves vLLM's own log back")
    p.add_argument("--gpu", choices=GPU_IDS, default=GPU_ID, help="D-021: a faster GPU for the one experiment")
    p.add_argument("--exp-prefix", help="D-021: sessions of one experiment share this prefix and its cap")
    p.add_argument("--exp-cap-usd", type=float, default=0.0)
    for name in ("down", "watchdog"):
        sub.add_parser(name).add_argument("--session", required=True)
    p = sub.add_parser("wait-ready")
    p.add_argument("--session", required=True)
    p.add_argument("--timeout-s", type=float, default=1800)
    p = sub.add_parser("diag-wait")
    p.add_argument("--session", required=True)
    p.add_argument("--timeout-s", type=float, default=1200)
    sub.add_parser("proof")
    args = parser.parse_args(argv)
    handler = {"estimate": cmd_estimate, "up": cmd_up, "down": cmd_down, "watchdog": cmd_watchdog,
               "wait-ready": cmd_wait_ready, "diag-wait": cmd_diag_wait, "proof": cmd_proof}[args.cmd]  # fmt: skip
    try:
        return handler(args)
    except Refused as exc:
        print(f"REFUSED: {exc}")
        return 2


if __name__ == "__main__":
    sys.exit(main())
