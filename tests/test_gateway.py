"""The gateway, over real 127.0.0.1 sockets against the fake backend (SIMULATED timings, behaviour only)."""

from __future__ import annotations

import json
import threading
import time
from pathlib import Path

import httpx
import pytest

from gateway.app import create_app
from gateway.config import Backend, Caller, GatewayConfig, key_hash
from gateway.fake_backend import create_fake
from gateway.serving import served

# One client for every test: building an httpx client costs 1.7-3.4 s on this machine (SSL context), which hid the
# rate limit and slowed every test (docs/verification-log.md, M4).
CLIENT = httpx.Client(trust_env=False)
KEY = "s11gw_test_key_for_pytest_only"
OTHER = "s11gw_second_test_key"


def _config(url: str, tmp: Path, **kw: object) -> GatewayConfig:
    base = {
        "callers": (Caller("tester", key_hash(KEY), 100.0, 100), Caller("slow", key_hash(OTHER), 1.0, 1)),
        "primary": Backend("primary", url, "fake", 10.0),
        "max_in_flight": 2,
        "max_queue": 2,
        "default_deadline_s": 5.0,
        "log_path": str(tmp / "gateway.jsonl"),
    }
    return GatewayConfig(**(base | kw))  # type: ignore[arg-type]


def _post(url: str, key: str = KEY, body: dict | None = None, **headers: str) -> httpx.Response:
    return CLIENT.post(
        f"{url}/v1/chat/completions",
        json=body or {"messages": [{"role": "user", "content": "SECRET-CONTENT-MARKER hello"}]},
        headers={"Authorization": f"Bearer {key}", **headers},
        timeout=30,
    )


def _log(tmp: Path) -> list[dict]:
    return [json.loads(line) for line in (tmp / "gateway.jsonl").read_text(encoding="utf-8").splitlines()]


def test_ok_and_traces_without_content(tmp_path: Path) -> None:
    fake, stats = create_fake(prefill_s=0.01, out_tokens=3, tokens_per_s=300)
    with served(fake) as backend, served(create_app(_config(backend, tmp_path))) as gw:
        parent = "00-" + "a" * 32 + "-" + "b" * 16 + "-01"
        r = _post(gw, traceparent=parent)
    assert r.status_code == 200 and r.json()["choices"][0]["message"]["content"].startswith("[SIMULATED]")
    assert r.headers["X-Trace-Id"] == "a" * 32
    assert stats.traceparents[0].startswith("00-" + "a" * 32)  # the trace goes on to the backend
    rows = _log(tmp_path)
    assert rows[0]["outcome"] == "ok" and rows[0]["caller"] == "tester" and rows[0]["tokens_out"] == 3
    assert "SECRET-CONTENT-MARKER" not in (tmp_path / "gateway.jsonl").read_text(encoding="utf-8")
    assert KEY not in (tmp_path / "gateway.jsonl").read_text(encoding="utf-8")


def test_unknown_key_is_refused_before_any_work(tmp_path: Path) -> None:
    fake, stats = create_fake()
    with served(fake) as backend, served(create_app(_config(backend, tmp_path))) as gw:
        assert _post(gw, key="wrong").status_code == 401
        assert CLIENT.post(f"{gw}/v1/chat/completions", json={}, timeout=5).status_code == 401
    assert stats.received == 0


def test_rate_limit_is_429_with_retry_after(tmp_path: Path) -> None:
    fake, stats = create_fake(prefill_s=0.01, out_tokens=1, tokens_per_s=500)
    with served(fake) as backend, served(create_app(_config(backend, tmp_path))) as gw:
        first, second = _post(gw, key=OTHER), _post(gw, key=OTHER)
    assert first.status_code == 200
    assert second.status_code == 429 and int(second.headers["Retry-After"]) >= 1
    assert stats.received == 1


def test_full_queue_is_503_with_retry_after_and_rules_hint(tmp_path: Path) -> None:
    fake, stats = create_fake(capacity=2, prefill_s=1.0, out_tokens=1)
    results: list[httpx.Response] = []
    with served(fake) as backend, served(create_app(_config(backend, tmp_path, max_in_flight=2, max_queue=2))) as gw:
        threads = [threading.Thread(target=lambda: results.append(_post(gw))) for _ in range(7)]
        for t in threads:
            t.start()
            time.sleep(0.03)
        for t in threads:
            t.join()
    codes = sorted(r.status_code for r in results)
    assert codes.count(200) == 4  # 2 running + 2 queued
    refused = [r for r in results if r.status_code == 503]
    assert len(refused) == 3
    assert all(int(r.headers["Retry-After"]) >= 1 and r.headers["X-S11-Fallback"] == "rules" for r in refused)
    assert stats.received == 4 and stats.peak_running <= 2


def test_deadline_in_queue_never_reaches_the_backend(tmp_path: Path) -> None:
    fake, stats = create_fake(capacity=1, prefill_s=1.5, out_tokens=1)
    results: list[httpx.Response] = []
    with served(fake) as backend, served(create_app(_config(backend, tmp_path, max_in_flight=1))) as gw:
        t = threading.Thread(target=lambda: results.append(_post(gw)))
        t.start()
        time.sleep(0.1)
        late = _post(gw, **{"X-Request-Deadline-Ms": "300"})
        t.join()
    assert late.status_code == 504 and late.json()["error"]["type"] == "deadline_in_queue"
    assert stats.received == 1


def test_deadline_upstream_is_504(tmp_path: Path) -> None:
    fake, _ = create_fake(prefill_s=2.0, out_tokens=1)
    with served(fake) as backend, served(create_app(_config(backend, tmp_path))) as gw:
        r = _post(gw, **{"X-Request-Deadline-Ms": "400"})
    assert r.status_code == 504 and r.json()["error"]["type"] == "deadline_upstream"


def test_a_caller_that_leaves_cancels_the_backend_call(tmp_path: Path) -> None:
    fake, stats = create_fake(prefill_s=0.1, out_tokens=200, tokens_per_s=50)  # about 4 s of generation
    with served(fake) as backend, served(create_app(_config(backend, tmp_path))) as gw:
        with pytest.raises(httpx.ReadTimeout):
            CLIENT.post(f"{gw}/v1/chat/completions", json={"messages": []},
                       headers={"Authorization": f"Bearer {KEY}"}, timeout=0.5)  # fmt: skip
        deadline = time.monotonic() + 5
        while stats.cancelled == 0 and time.monotonic() < deadline:
            time.sleep(0.05)
    assert stats.cancelled == 1 and stats.completed == 0
    assert any(row["outcome"] == "client_cancelled" for row in _log(tmp_path))


def test_backend_failure_falls_back_then_circuit_opens(tmp_path: Path) -> None:
    broken, broken_stats = create_fake(fail_every=1)
    spare, spare_stats = create_fake(prefill_s=0.01, out_tokens=1, tokens_per_s=500)
    with served(broken) as primary, served(spare) as fallback:
        config = _config(primary, tmp_path, fallback=Backend("fallback", fallback, "spare", 5.0), circuit_failures=2)
        with served(create_app(config)) as gw:
            answers = [_post(gw) for _ in range(4)]
    assert all(a.status_code == 200 and a.headers["X-S11-Backend"] == "fallback" for a in answers)
    assert broken_stats.received == 2  # after 2 failures the circuit opens and the primary is skipped
    assert spare_stats.completed == 4


def test_no_backend_left_is_503_rules(tmp_path: Path) -> None:
    broken, _ = create_fake(fail_every=1)
    with served(broken) as primary, served(create_app(_config(primary, tmp_path))) as gw:
        r = _post(gw)
    assert r.status_code == 503 and r.headers["X-S11-Fallback"] == "rules" and "Retry-After" in r.headers


def test_kill_switch(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    fake, stats = create_fake()
    monkeypatch.setenv("S11_KILL_SWITCH", "true")
    with served(fake) as backend, served(create_app(_config(backend, tmp_path))) as gw:
        r = _post(gw)
    assert r.status_code == 503 and r.json()["error"]["type"] == "kill_switch" and stats.received == 0


def test_streaming_measures_ttft_and_releases_the_slot(tmp_path: Path) -> None:
    fake, stats = create_fake(prefill_s=0.3, out_tokens=10, tokens_per_s=100)
    with served(fake) as backend, served(create_app(_config(backend, tmp_path, max_in_flight=1))) as gw:
        with CLIENT.stream("POST", f"{gw}/v1/chat/completions", json={"messages": [], "stream": True},
                          headers={"Authorization": f"Bearer {KEY}"}, timeout=10) as r:  # fmt: skip
            lines = [line for line in r.iter_lines() if line.startswith("data: ")]
        stats_after = CLIENT.get(f"{gw}/stats", timeout=5).json()
    assert lines[-1] == "data: [DONE]"
    row = _log(tmp_path)[-1]
    assert row["stream"] and row["outcome"] == "ok" and row["ttft_ms"] >= 250 and row["tokens_out"] == 10
    assert stats_after["in_flight"] == 0 and stats.completed == 1


def test_keys_are_hashed_and_written_to_a_file(tmp_path: Path) -> None:
    from gateway import keys

    path, entry = keys.new("console", tmp_path)
    key = path.read_text(encoding="utf-8").strip()
    name, _, digest = entry.partition(":")
    assert name == "console" and digest == key_hash(key) and key not in entry
    with pytest.raises(FileExistsError):
        keys.new("console", tmp_path)
