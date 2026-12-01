"""M6's raw-request load: the plan follows arm A's token mix, a stream is timed right, errors are counted."""

from __future__ import annotations

import asyncio
import importlib.util
import json
from pathlib import Path

import httpx

SPEC = importlib.util.spec_from_file_location("m6_load", Path(__file__).resolve().parents[1] / "scripts" / "m6_load.py")
assert SPEC and SPEC.loader
m6 = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(m6)


def test_plan_size_and_mix() -> None:
    assert len(m6.plan(1)) == 8 and len(m6.plan(16)) == 64
    big = m6.plan(32) + m6.plan(16) + m6.plan(8)
    drafts = sum(1 for _p, o in big if o == 1_000) / len(big)
    assert 0.12 < drafts < 0.40  # about a quarter are the long draft turn
    assert m6.plan(4) == m6.plan(4)  # seeded


def test_server_root() -> None:
    assert m6.server_root("https://p-8000.proxy.runpod.net/v1") == "https://p-8000.proxy.runpod.net"


def test_filler_is_synthetic_and_sized() -> None:
    text = m6.filler(2_500, 1)
    assert len(text.split()) == 2_500 and set(text.split()) <= set(m6.WORDS)


def _stream(_request: httpx.Request) -> httpx.Response:
    lines = [
        {"choices": [{"delta": {"content": "a"}}]},
        {"choices": [{"delta": {"content": "b"}}]},
        {"choices": [{"delta": {"content": "c"}}]},
        {"choices": [], "usage": {"prompt_tokens": 2_480, "completion_tokens": 3}},
    ]
    body = "".join(f"data: {json.dumps(x)}\n\n" for x in lines) + "data: [DONE]\n\n"
    return httpx.Response(200, text=body, headers={"content-type": "text/event-stream"})


def _run(handler) -> dict:
    async def go() -> dict:
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            return await m6._one(client, "http://x/v1/chat/completions", "k", "m", 10, 3, 1)

    return asyncio.run(go())


def test_one_streamed_request() -> None:
    r = _run(_stream)
    assert r["ok"] and r["completion_tokens"] == 3 and r["prompt_tokens"] == 2_480
    assert r["ttft_s"] is not None and r["itl_s"] is not None and r["e2e_s"] >= r["ttft_s"]


def test_errors_are_counted_not_raised() -> None:
    assert _run(lambda _r: httpx.Response(429)) == {"ok": False, "error": "HTTP 429"}
    s = m6.summarise(2, [{"ok": False, "error": "HTTP 429"}, _run(_stream)], 1.0)
    assert (s["requests"], s["ok"], s["errors"], s["error_kinds"]) == (2, 1, 1, ["HTTP 429"])
    assert s["output_tokens_per_s"] == 3.0
