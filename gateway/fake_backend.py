"""A fake OpenAI-compatible model server for tests and the overload drill. **It is not a model.**

It behaves like a server with `capacity` generation slots (llama-server `--parallel N`, vLLM max sequences): beyond
that, requests wait inside it. Each request takes `prefill_s`, then emits `out_tokens` at `tokens_per_s`, streaming
or not. It counts requests that the caller cancelled mid-generation (the connection closed), which is how the
gateway's cancellation is proven. `fail_every` makes every n-th request answer 500. Numbers from it are SIMULATED.
"""

from __future__ import annotations

import asyncio
import json
import time
from dataclasses import dataclass, field
from typing import Any

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, StreamingResponse


@dataclass
class FakeStats:
    received: int = 0
    completed: int = 0
    cancelled: int = 0
    failed: int = 0
    peak_running: int = 0
    running: int = 0
    traceparents: list[str] = field(default_factory=list)


def create_fake(
    capacity: int = 2,
    prefill_s: float = 0.2,
    tokens_per_s: float = 50.0,
    out_tokens: int = 40,
    fail_every: int = 0,
    reply: dict[str, Any] | None = None,
) -> tuple[FastAPI, FakeStats]:
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    stats = FakeStats()
    slots = asyncio.Semaphore(capacity)

    def message() -> dict[str, Any]:
        return reply or {"role": "assistant", "content": "[SIMULATED] " + "word " * out_tokens}

    @app.get("/health")
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    async def generate(request: Request) -> bool:
        """Sleeps through prefill and decode in small steps; False if the caller went away."""
        await asyncio.sleep(prefill_s)
        step = 1.0 / tokens_per_s
        for _ in range(out_tokens):
            if await request.is_disconnected():
                return False
            await asyncio.sleep(step)
        return True

    @app.post("/v1/chat/completions")
    async def chat(request: Request) -> Any:
        body = await request.json()
        stats.received += 1
        stats.traceparents.append(request.headers.get("traceparent", ""))
        number = stats.received
        if fail_every and number % fail_every == 0:
            stats.failed += 1
            return JSONResponse({"error": "simulated failure"}, status_code=500)
        prompt_tokens = sum(len(str(m.get("content", ""))) // 4 for m in body.get("messages", []))
        usage = {"prompt_tokens": prompt_tokens, "completion_tokens": out_tokens}
        if not body.get("stream"):
            async with slots:
                stats.running += 1
                stats.peak_running = max(stats.peak_running, stats.running)
                try:
                    finished = await generate(request)
                finally:
                    stats.running -= 1
            if not finished:
                stats.cancelled += 1
                return JSONResponse({"error": "cancelled"}, status_code=499)
            stats.completed += 1
            return {
                "id": f"fake-{number}",
                "object": "chat.completion",
                "created": int(time.time()),
                "model": body.get("model", "fake"),
                "choices": [{"index": 0, "message": message(), "finish_reason": "stop"}],
                "usage": usage,
            }

        async def events() -> Any:
            async with slots:
                stats.running += 1
                stats.peak_running = max(stats.peak_running, stats.running)
                try:
                    await asyncio.sleep(prefill_s)
                    for i in range(out_tokens):
                        delta = {"content": "word "} if i else {"role": "assistant", "content": "[SIMULATED] "}
                        chunk = {"id": f"fake-{number}", "object": "chat.completion.chunk",
                                 "choices": [{"index": 0, "delta": delta, "finish_reason": None}]}  # fmt: skip
                        yield f"data: {json.dumps(chunk)}\n\n".encode()
                        await asyncio.sleep(1.0 / tokens_per_s)
                    final = {"id": f"fake-{number}", "object": "chat.completion.chunk", "choices": [], "usage": usage}
                    yield f"data: {json.dumps(final)}\n\n".encode()
                    yield b"data: [DONE]\n\n"
                    stats.completed += 1
                except asyncio.CancelledError:
                    stats.cancelled += 1
                    raise
                finally:
                    stats.running -= 1

        return StreamingResponse(events(), media_type="text/event-stream")

    return app, stats
