"""The gateway's HTTP app (FastAPI). Run: `python -m gateway --port 8090` (binds 127.0.0.1 only).

POST /v1/chat/completions, OpenAI-compatible, streaming or not:
  401 no or unknown key | 429 over the caller's rate | 503 queue full, kill switch, or no backend (with
  `X-S11-Fallback: rules`: the caller's loop keeps the rules result) | 504 the deadline passed | 502 the backend
  answered badly. Every 429 and 503 carries `Retry-After`. A caller that goes away cancels the backend call.
GET /healthz (process up), /readyz (primary reachable), /stats (counters, no content).

Deadline: `X-Request-Deadline-Ms` (relative, capped), else the default. Trace: `traceparent` is passed on and its
trace ID returned as `X-Trace-Id`; one JSON line per request goes to the log. Bodies are never logged.
"""

from __future__ import annotations

import asyncio
import contextlib
import json
import os
import re
import secrets
import time
from collections import Counter
from collections.abc import AsyncIterator
from dataclasses import dataclass, field
from typing import Any

import httpx
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, Response, StreamingResponse

from gateway.admission import Admission, DeadlineInQueue, QueueFull, TokenBucket, retry_after_header
from gateway.config import Backend, GatewayConfig

TRACEPARENT = re.compile(r"^00-([0-9a-f]{32})-([0-9a-f]{16})-[0-9a-f]{2}$")
DISCONNECT_POLL_S = 0.1


class BackendFailed(Exception):
    def __init__(self, reason: str, status: int | None = None) -> None:
        super().__init__(reason)
        self.reason, self.status = reason, status


@dataclass
class Circuit:
    failures_to_open: int
    cooldown_s: float
    failures: int = 0
    opened_at: float | None = None

    def allow(self, now: float) -> bool:
        if self.opened_at is None:
            return True
        if now - self.opened_at >= self.cooldown_s:
            return True  # half-open: one call decides
        return False

    def success(self) -> None:
        self.failures, self.opened_at = 0, None

    def failure(self, now: float) -> None:
        self.failures += 1
        if self.failures >= self.failures_to_open:
            self.opened_at = now


@dataclass
class State:
    config: GatewayConfig
    admission: Admission
    buckets: dict[str, TokenBucket] = field(default_factory=dict)
    circuit: Circuit | None = None
    counters: Counter = field(default_factory=Counter)
    client: httpx.AsyncClient | None = None
    log: Any = None


def _trace(request: Request) -> tuple[str, str]:
    incoming = request.headers.get("traceparent", "")
    match = TRACEPARENT.match(incoming)
    trace_id = match.group(1) if match else secrets.token_hex(16)
    return trace_id, f"00-{trace_id}-{secrets.token_hex(8)}-01"


def _usage(body: dict[str, Any]) -> tuple[int, int]:
    usage = body.get("usage") or {}
    return int(usage.get("prompt_tokens") or 0), int(usage.get("completion_tokens") or 0)


def _headers_for(backend: Backend, traceparent: str) -> dict[str, str]:
    headers = {"traceparent": traceparent, "content-type": "application/json"}
    if backend.api_key_env and os.environ.get(backend.api_key_env):
        headers["authorization"] = f"Bearer {os.environ[backend.api_key_env]}"
    return headers


def create_app(config: GatewayConfig, transport: httpx.AsyncBaseTransport | None = None) -> FastAPI:
    state = State(
        config,
        Admission(config.max_in_flight, config.max_queue),
        circuit=Circuit(config.circuit_failures, config.circuit_cooldown_s),
    )

    @contextlib.asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
        state.client = httpx.AsyncClient(transport=transport, timeout=None, trust_env=False)  # noqa: S113 (per call)
        if config.log_path:
            state.log = open(config.log_path, "a", encoding="utf-8", newline="\n")
        try:
            yield
        finally:
            await state.client.aclose()
            if state.log:
                state.log.close()

    app = FastAPI(title="Stage 11 gateway", docs_url=None, redoc_url=None, openapi_url=None, lifespan=lifespan)
    app.state.s11 = state

    def record(row: dict[str, Any]) -> None:
        state.counters[row["outcome"]] += 1
        if state.log:
            state.log.write(json.dumps(row, sort_keys=True) + "\n")
            state.log.flush()

    def refuse(status: int, outcome: str, row: dict[str, Any], retry_after: float | None = None,
               fallback: bool = False) -> JSONResponse:  # fmt: skip
        headers = {"X-Trace-Id": row["trace_id"]}
        if retry_after is not None:
            headers["Retry-After"] = retry_after_header(
                retry_after, config.retry_after_floor_s, config.retry_after_cap_s
            )
            row["retry_after_s"] = int(headers["Retry-After"])
        if fallback:
            headers["X-S11-Fallback"] = "rules"
        row.update(status=status, outcome=outcome, total_ms=round((time.monotonic() - row["_t0"]) * 1000, 1))
        record({k: v for k, v in row.items() if not k.startswith("_")})
        return JSONResponse({"error": {"type": outcome}}, status_code=status, headers=headers)

    async def call(backend: Backend, payload: dict[str, Any], traceparent: str, timeout_s: float) -> dict[str, Any]:
        assert state.client is not None
        body = dict(payload, model=backend.model, stream=False)
        try:
            response = await state.client.post(
                f"{backend.base_url}/v1/chat/completions",
                json=body,
                headers=_headers_for(backend, traceparent),
                timeout=min(timeout_s, backend.timeout_s),
            )
        except httpx.TimeoutException as exc:
            raise BackendFailed("timeout") from exc
        except httpx.HTTPError as exc:
            raise BackendFailed("unreachable") from exc
        if response.status_code >= 500 or response.status_code == 429:
            raise BackendFailed("backend_status", response.status_code)
        if response.status_code >= 400:
            raise BackendFailed("backend_rejected", response.status_code)
        return response.json()

    async def watch_disconnect(request: Request, task: asyncio.Task) -> None:
        while not task.done():
            if await request.is_disconnected():
                task.cancel()
                return
            await asyncio.sleep(DISCONNECT_POLL_S)

    @app.get("/healthz")
    async def healthz() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/readyz")
    async def readyz() -> Response:
        assert state.client is not None
        try:
            r = await state.client.get(f"{config.primary.base_url}/health", timeout=2.0)
            ok = r.status_code < 500
        except httpx.HTTPError:
            ok = False
        return JSONResponse({"ready": ok}, status_code=200 if ok else 503)

    @app.get("/stats")
    async def stats() -> dict[str, Any]:
        a = state.admission
        return {
            "outcomes": dict(state.counters),
            "in_flight": a.in_flight,
            "waiting": a.waiting,
            "peak_waiting": a.peak_waiting,
            "max_in_flight": a.max_in_flight,
            "max_queue": a.max_queue,
            "circuit_open": state.circuit.opened_at is not None if state.circuit else False,
        }

    @app.post("/v1/chat/completions")
    async def chat(request: Request) -> Response:  # noqa: PLR0911  (one return per refusal)
        t0 = time.monotonic()
        trace_id, traceparent = _trace(request)
        row: dict[str, Any] = {"_t0": t0, "trace_id": trace_id, "at": time.time(), "path": "chat"}
        auth = request.headers.get("authorization", "")
        caller = config.caller_for(auth[7:] if auth.lower().startswith("bearer ") else None)
        if caller is None:
            return refuse(401, "unauthenticated", row)
        row["caller"] = caller.name
        if os.environ.get("S11_KILL_SWITCH", "").lower() == "true":
            return refuse(503, "kill_switch", row, retry_after=config.retry_after_cap_s, fallback=True)
        bucket = state.buckets.setdefault(caller.name, TokenBucket(caller.rate_per_s, caller.burst))
        wait = bucket.take()
        if wait > 0:
            return refuse(429, "rate_limited", row, retry_after=wait)
        try:
            requested = float(request.headers.get("x-request-deadline-ms", "0")) / 1000
        except ValueError:
            requested = 0.0
        budget = min(requested or config.default_deadline_s, config.max_deadline_s)
        deadline = t0 + budget
        row["deadline_s"] = round(budget, 3)
        try:
            payload = await request.json()
        except (json.JSONDecodeError, UnicodeDecodeError):
            return refuse(400, "bad_json", row)
        stream = bool(payload.get("stream"))
        row["stream"] = stream
        try:
            queued = await state.admission.acquire(deadline)
        except QueueFull as full:
            return refuse(503, "queue_full", row, retry_after=full.retry_after_s, fallback=True)
        except DeadlineInQueue:
            return refuse(504, "deadline_in_queue", row)
        row["queued_ms"] = round(queued * 1000, 1)
        released = False

        async def release() -> None:
            nonlocal released
            if not released:
                released = True
                await state.admission.release()

        try:
            if stream:
                return await _stream(request, payload, traceparent, deadline, row, release)
            return await _once(request, payload, traceparent, deadline, row)
        finally:
            if not stream:
                await release()

    async def _once(request: Request, payload: dict[str, Any], traceparent: str, deadline: float,
                    row: dict[str, Any]) -> Response:  # fmt: skip
        backends = [config.primary] + ([config.fallback] if config.fallback else [])
        last: BackendFailed | None = None
        for backend in backends:
            now = time.monotonic()
            if backend is config.primary and state.circuit and not state.circuit.allow(now):
                last = BackendFailed("circuit_open")
                continue
            remaining = deadline - now
            if remaining <= 0:
                break
            started = time.monotonic()
            task = asyncio.create_task(call(backend, payload, traceparent, remaining))
            watcher = asyncio.create_task(watch_disconnect(request, task))
            try:
                body = await asyncio.wait_for(task, timeout=remaining)
            except asyncio.CancelledError:
                watcher.cancel()
                row["upstream_ms"] = round((time.monotonic() - started) * 1000, 1)
                row.update(status=499, outcome="client_cancelled", backend=backend.name)
                row["total_ms"] = round((time.monotonic() - row["_t0"]) * 1000, 1)
                record({k: v for k, v in row.items() if not k.startswith("_")})
                return Response(status_code=499)
            except TimeoutError:
                watcher.cancel()
                if backend is config.primary and state.circuit:
                    state.circuit.failure(time.monotonic())
                return refuse(504, "deadline_upstream", row | {"backend": backend.name})
            except BackendFailed as failed:
                watcher.cancel()
                if failed.reason == "timeout" and time.monotonic() >= deadline - 0.05:
                    # the client's timeout is the deadline: it ran out at the backend, not a backend fault
                    return refuse(504, "deadline_upstream", row | {"backend": backend.name})
                last = failed
                if failed.reason == "backend_rejected":
                    return refuse(
                        502, "backend_rejected", row | {"backend": backend.name, "upstream_status": failed.status}
                    )
                if backend is config.primary and state.circuit:
                    state.circuit.failure(time.monotonic())
                continue
            watcher.cancel()
            elapsed = time.monotonic() - started
            if backend is config.primary and state.circuit:
                state.circuit.success()
            state.admission.record_service(elapsed)
            tokens_in, tokens_out = _usage(body)
            row.update(
                status=200,
                outcome="ok" if backend is config.primary else "ok_fallback",
                backend=backend.name,
                upstream_ms=round(elapsed * 1000, 1),
                tokens_in=tokens_in,
                tokens_out=tokens_out,
                total_ms=round((time.monotonic() - row["_t0"]) * 1000, 1),
            )
            record({k: v for k, v in row.items() if not k.startswith("_")})
            return JSONResponse(body, headers={"X-Trace-Id": row["trace_id"], "X-S11-Backend": backend.name})
        reason = last.reason if last else "deadline"
        return refuse(503, f"backend_{reason}", row, retry_after=config.retry_after_floor_s, fallback=True)

    async def _stream(request: Request, payload: dict[str, Any], traceparent: str, deadline: float,
                      row: dict[str, Any], release: Any) -> Response:  # fmt: skip
        """Streaming goes to the primary only (no mid-stream fallback). The slot is held until the stream ends."""
        assert state.client is not None
        backend = config.primary
        if state.circuit and not state.circuit.allow(time.monotonic()):
            await release()
            return refuse(503, "backend_circuit_open", row, retry_after=config.retry_after_floor_s, fallback=True)
        body = dict(payload, model=backend.model, stream=True)
        body.setdefault("stream_options", {"include_usage": True})
        started = time.monotonic()
        try:
            upstream = await state.client.send(
                state.client.build_request(
                    "POST",
                    f"{backend.base_url}/v1/chat/completions",
                    json=body,
                    headers=_headers_for(backend, traceparent),
                    timeout=max(deadline - started, 0.1),
                ),
                stream=True,
            )
        except httpx.HTTPError:
            await release()
            if state.circuit:
                state.circuit.failure(time.monotonic())
            return refuse(503, "backend_unreachable", row, retry_after=config.retry_after_floor_s, fallback=True)
        if upstream.status_code >= 400:
            await upstream.aclose()
            await release()
            if upstream.status_code >= 500 and state.circuit:
                state.circuit.failure(time.monotonic())
            return refuse(502 if upstream.status_code < 500 else 503, "backend_status", row,
                          retry_after=config.retry_after_floor_s if upstream.status_code >= 500 else None,
                          fallback=upstream.status_code >= 500)  # fmt: skip

        async def relay() -> AsyncIterator[bytes]:
            first: float | None = None
            outcome, tokens = "ok", (0, 0)
            try:
                async for chunk in upstream.aiter_bytes():
                    if first is None:
                        first = time.monotonic()
                    for line in chunk.decode("utf-8", "replace").splitlines():
                        if line.startswith("data: {") and '"usage"' in line:
                            with contextlib.suppress(json.JSONDecodeError):
                                tokens = _usage(json.loads(line[6:]))
                    if time.monotonic() > deadline:
                        outcome = "deadline_mid_stream"
                        break
                    yield chunk
            except asyncio.CancelledError:
                outcome = "client_cancelled"
                raise
            finally:
                await upstream.aclose()  # closing the connection is how llama-server and vLLM stop generating
                await release()
                if state.circuit:
                    state.circuit.success()
                end = time.monotonic()
                state.admission.record_service(end - started)
                row.update(
                    status=200,
                    outcome=outcome,
                    backend=backend.name,
                    ttft_ms=round((first - started) * 1000, 1) if first else None,
                    upstream_ms=round((end - started) * 1000, 1),
                    tokens_in=tokens[0],
                    tokens_out=tokens[1],
                    total_ms=round((end - row["_t0"]) * 1000, 1),
                )
                record({k: v for k, v in row.items() if not k.startswith("_")})

        return StreamingResponse(
            relay(), media_type="text/event-stream", headers={"X-Trace-Id": row["trace_id"], "X-S11-Backend": "primary"}
        )

    return app
