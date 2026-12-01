"""The driver refuses before anything runs: no paid call without a go, no sealed run without a freeze."""

from __future__ import annotations

import argparse
from pathlib import Path

import pytest

from bench import driver, profiles
from s11 import freeze, runtime


def _args(**kw: object) -> argparse.Namespace:
    base = {
        "runtime": "mock",
        "dataset": "s9v1",
        "split": "dev",
        "cases": "",
        "run_id": "t",
        "run_limit_usd": None,
        "confirm_paid": False,
        "simulated_delay": None,
        "time_scale": 1.0,
        "arm": "a",
    }
    return argparse.Namespace(**(base | kw))


def test_live_needs_confirm_paid() -> None:
    with pytest.raises(driver.Refused, match="--confirm-paid"):
        driver.guard(_args(runtime="live"))


def test_live_needs_a_run_limit() -> None:
    with pytest.raises(driver.Refused, match="--run-limit-usd"):
        driver.guard(_args(runtime="live", confirm_paid=True))


def test_live_refuses_simulated_time() -> None:
    with pytest.raises(driver.Refused, match="mock runs only"):
        driver.guard(_args(runtime="live", confirm_paid=True, run_limit_usd=1.0, simulated_delay=1.0))


def test_live_needs_preflight_ready(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(driver.preflight, "ENV_FILE", tmp_path / ".env")  # no file: nothing set
    for name in ("ANTHROPIC_API_KEY", "ANTHROPIC_MODEL", "AI_PROVIDER", "FEATURE_LIVE_AI"):
        monkeypatch.delenv(name, raising=False)
    with pytest.raises(driver.Refused, match="NOT READY"):
        driver.guard(_args(runtime="live", confirm_paid=True, run_limit_usd=1.0))


def test_sealed_never_runs_on_mock() -> None:
    with pytest.raises(driver.Refused, match="only live"):
        driver.guard(_args(dataset="sealed", split="heldout"))


def test_sealed_needs_the_arm_frozen(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(driver.preflight, "check", lambda *_a: ([], True))
    monkeypatch.setattr(driver.preflight, "env_file_problems", lambda *_a: [])
    monkeypatch.setattr(driver, "load_dotenv", lambda *_a, **_k: None)
    monkeypatch.setattr(freeze, "differences", lambda _arm: ["s11/runtime.py"])
    with pytest.raises(driver.Refused, match="isn't frozen"):
        driver.guard(_args(runtime="live", confirm_paid=True, run_limit_usd=1.0, dataset="sealed", split="heldout"))


def test_sealed_needs_a_clean_tree(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(driver.preflight, "check", lambda *_a: ([], True))
    monkeypatch.setattr(driver.preflight, "env_file_problems", lambda *_a: [])
    monkeypatch.setattr(driver, "load_dotenv", lambda *_a, **_k: None)
    monkeypatch.setattr(freeze, "differences", lambda _arm: [])
    monkeypatch.setattr(driver, "_pin_ok", lambda: True)
    monkeypatch.setattr(freeze, "tree_dirty", lambda: [" M s11/runtime.py"])
    with pytest.raises(driver.Refused, match="clean"):
        driver.guard(_args(runtime="live", confirm_paid=True, run_limit_usd=1.0, dataset="sealed", split="heldout"))


def test_runtime_refuses_live_without_settings(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in ("ANTHROPIC_API_KEY", "AI_PROVIDER", "FEATURE_LIVE_AI", "ANTHROPIC_MODEL"):
        monkeypatch.delenv(name, raising=False)
    with pytest.raises(runtime.RunRefused, match="isn't set up"):
        runtime.build(runtime.LIVE, "t", 1.0)
    with pytest.raises(runtime.RunRefused, match="run limit"):
        runtime.build(runtime.LIVE, "t", 0.0)


def test_mock_runtime_uses_the_app_wrapping() -> None:
    from app.adapters.circuit import GuardedModel

    shared = runtime.build(runtime.MOCK, "t")
    assert isinstance(shared.provider, GuardedModel)  # the breaker, as runtime_from_settings gives live
    assert shared.budget is None and shared.label.startswith("MOCK")
    worker = shared.for_worker(__import__("s11.timing", fromlist=["Recorder"]).Recorder())
    assert type(worker.provider).__name__ == "TimedProvider"


def test_simulated_delay_wraps_mock_only() -> None:
    with pytest.raises(ValueError, match="mock providers only"):
        runtime.SimulatedDelay(type("Live", (), {"is_mock": False})(), 1.0)


def test_profiles_come_from_targets() -> None:
    burst = profiles.open_schedule("burst_10x_base", 1)
    assert burst.rate_per_hour == 90 and burst.duration_s == 1200
    assert burst.arrivals_s == profiles.open_schedule("burst_10x_base", 1).arrivals_s  # seeded
    assert burst.arrivals_s != profiles.open_schedule("burst_10x_base", 2).arrivals_s
    assert 10 < len(burst.arrivals_s) < 60
    group = profiles.open_schedule("group_100_properties", 1)
    assert group.rate_per_hour == 450
    assert profiles.sweep_steps() == [1, 2, 4, 8, 16, 32]


def test_harness_gauge() -> None:
    attempts = [{"calls": {"retrieval:get_member": {"n": 2, "ms": 100.0}, "write:x": {"n": 1, "ms": 999.0}}}]
    assert driver.retrieval_ms_per_call(attempts) == 50.0
    assert driver.retrieval_ms_per_call([{"calls": {}}]) is None


def test_freeze_detects_a_change(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    (tmp_path / "arms" / "x").mkdir(parents=True)
    (tmp_path / "s11").mkdir()
    (tmp_path / "s11" / "a.py").write_text("one\n", encoding="utf-8")
    monkeypatch.setattr(freeze, "ROOT", tmp_path)
    assert "is missing" in freeze.differences("x")[0]
    import json

    freeze.freeze_file("x").write_text(json.dumps({"files_sha256_lf": freeze.hashes("x")}), encoding="utf-8")
    assert freeze.differences("x") == []
    (tmp_path / "s11" / "a.py").write_text("two\n", encoding="utf-8")
    assert freeze.differences("x") == ["s11/a.py"]
