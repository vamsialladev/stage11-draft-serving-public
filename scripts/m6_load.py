"""M6 raw-request load: the self-hosted server's own speed at each concurrency level, apart from Stage 9's loop.

    vendor/stage9/.venv/Scripts/python.exe scripts/m6_load.py --run-id m6-c1-raw-1 --levels 1,2,4,8,16,32

Requests follow arm A's measured token mix (spend ledger, 1,609 sealed held-out calls, 2026-11-28): input p50 2,489
tokens (p10 2,135, p90 2,964); output p50 145, p90 1,069. So 3 of 4 requests ask for 150 output tokens on a
~2,500-token prompt and 1 of 4 for 1,000 on a ~3,000-token prompt (the draft turn). `ignore_eos` makes the server
produce exactly that many tokens. Prompts are synthetic filler (no case data). Streaming gives time to first token
(TTFT) and the mean gap between tokens (ITL); E2E is the whole request. Everything crosses RunPod's proxy from this
laptop, as arm C's harness does, so these times include that network hop; the server's own token counts come from
`usage`. Writes `results/gpu/<run-id>/load.json`. Stops a level at the first 5xx/429 burst (over 10% errors).
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import random
import sys
import time
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from s11.stats import summary  # noqa: E402


def server_root(url: str) -> str:
    """As `s11.runtime.server_root` (not imported: that pulls in Stage 9): drop a trailing /v1."""
    url = url.strip().rstrip("/")
    return url[: -len("/v1")] if url.endswith("/v1") else url


MIX = ((0.75, 2_500, 150), (0.25, 3_000, 1_000))  # (share, prompt tokens, output tokens)
WORDS = "guest stay member points policy night rate room booking refund tier status".split()


def plan(level: int, seed: int = 20261128) -> list[tuple[int, int]]:
    """Requests for one level: max(8, 4 x level), drawn from MIX with a fixed seed."""
    rng = random.Random(seed + level)
    out = []
    for _ in range(max(8, 4 * level)):
        roll, acc = rng.random(), 0.0
        for share, prompt, output in MIX:
            acc += share
            if roll < acc:
                out.append((prompt, output))
                break
        else:
            out.append(MIX[-1][1:])
    return out


def filler(tokens: int, seed: int) -> str:
    """About `tokens` tokens of synthetic words (roughly one token per word plus spaces); the server's count is used."""
    rng = random.Random(seed)
    return " ".join(rng.choice(WORDS) for _ in range(tokens))


def summarise(level: int, results: list[dict[str, Any]], wall_s: float) -> dict[str, Any]:
    ok = [r for r in results if r.get("ok")]
    out_tokens = sum(r.get("completion_tokens", 0) for r in ok)
    return {
        "level": level,
        "requests": len(results),
        "ok": len(ok),
        "errors": len(results) - len(ok),
        "error_kinds": sorted({r.get("error", "") for r in results if not r.get("ok")}),
        "ttft_s": summary([r["ttft_s"] for r in ok if r.get("ttft_s") is not None]),
        "itl_s": summary([r["itl_s"] for r in ok if r.get("itl_s") is not None]),
        "e2e_s": summary([r["e2e_s"] for r in ok]),
        "prompt_tokens": summary([r.get("prompt_tokens", 0) for r in ok]),
        "output_tokens_per_s": round(out_tokens / wall_s, 2) if wall_s > 0 else None,
        "wall_s": round(wall_s, 3),
    }


async def _one(client: Any, url: str, key: str, model: str, prompt: int, output: int, seed: int) -> dict[str, Any]:
    body = {
        "model": model,
        "messages": [{"role": "user", "content": filler(prompt, seed)}],
        "max_tokens": output,
        "ignore_eos": True,
        "stream": True,
        "stream_options": {"include_usage": True},
    }
    started, first, last, gaps, usage = time.perf_counter(), None, None, [], {}
    try:
        async with client.stream("POST", url, json=body, headers={"Authorization": f"Bearer {key}"}) as response:
            if response.status_code != 200:
                return {"ok": False, "error": f"HTTP {response.status_code}"}
            async for line in response.aiter_lines():
                if not line.startswith("data: ") or line == "data: [DONE]":
                    continue
                chunk = json.loads(line[6:])
                usage = chunk.get("usage") or usage
                if any((c.get("delta") or {}).get("content") for c in chunk.get("choices") or []):
                    now = time.perf_counter()
                    if first is None:
                        first = now
                    elif last is not None:
                        gaps.append(now - last)
                    last = now
    except Exception as exc:  # noqa: BLE001 - every failure is a counted error, never a crash
        return {"ok": False, "error": type(exc).__name__}
    end = time.perf_counter()
    return {
        "ok": True,
        "ttft_s": None if first is None else first - started,
        "itl_s": sum(gaps) / len(gaps) if gaps else None,
        "e2e_s": end - started,
        "prompt_tokens": int(usage.get("prompt_tokens") or 0),
        "completion_tokens": int(usage.get("completion_tokens") or 0),
    }


async def _level(url: str, key: str, model: str, level: int) -> dict[str, Any]:
    import httpx

    requests = plan(level)
    gate = asyncio.Semaphore(level)
    limits = httpx.Limits(max_connections=level + 2, max_keepalive_connections=level + 2)
    async with httpx.AsyncClient(timeout=180, trust_env=False, limits=limits) as client:

        async def run(i: int, prompt: int, output: int) -> dict[str, Any]:
            async with gate:
                return await _one(client, url, key, model, prompt, output, seed=level * 1000 + i)

        started = time.perf_counter()
        results = await asyncio.gather(*(run(i, p, o) for i, (p, o) in enumerate(requests)))
        return summarise(level, list(results), time.perf_counter() - started)


def main(argv: list[str] | None = None) -> int:
    from dotenv import load_dotenv

    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--levels", default="1,2,4,8,16,32")
    args = parser.parse_args(argv)
    load_dotenv(ROOT / ".env", override=False)
    names = ("S11_ARMC_BASE_URL", "S11_ARMC_MODEL", "S11_VLLM_API_KEY")
    base, model, key = (os.environ.get(n, "").strip() for n in names)
    if not (base.startswith("https://") and model and len(key) >= 32):
        print("REFUSED: set S11_ARMC_BASE_URL (https), S11_ARMC_MODEL and S11_VLLM_API_KEY")
        return 2
    folder = ROOT / "results" / "gpu" / args.run_id
    if folder.exists():
        print(f"REFUSED: {folder} exists")
        return 2
    folder.mkdir(parents=True)
    levels = []
    for level in (int(x) for x in args.levels.split(",")):
        result = asyncio.run(_level(server_root(base) + "/v1/chat/completions", key, model, level))
        levels.append(result)
        print(
            f"level {level}: {result['ok']}/{result['requests']} ok, TTFT p50 {result['ttft_s']['p50']}, "
            f"E2E p95 {result['e2e_s']['p95']}, {result['output_tokens_per_s']} output tok/s"
        )
        (folder / "load.json").write_text(
            json.dumps({"run_id": args.run_id, "model": model, "mix": MIX, "levels": levels}, indent=2) + "\n",
            encoding="utf-8",
        )
        if result["errors"] > 0.1 * result["requests"]:
            print(f"stopping: {result['errors']} errors at level {level} ({result['error_kinds']})")
            break
    return 0


if __name__ == "__main__":
    sys.exit(main())
