"""End to end on mock: Stage 9's app path really runs, is timed, and nothing leaks into results/ or Stage 9."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from bench import driver

pytestmark = pytest.mark.slow


def _run(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, argv: list[str]) -> Path:
    monkeypatch.setattr(driver, "RESULTS", tmp_path)
    assert driver.main(argv) == 0
    folders = list((tmp_path / "mock").iterdir())
    assert len(folders) == 1
    return folders[0]


def test_sequential_mock_through_the_app_path(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    from app.ai import loop
    from app.services import conventional

    before = (conventional.search_policy, conventional.start_investigation, loop.problems_with)
    folder = _run(
        monkeypatch,
        tmp_path,
        ["sequential", "--runtime", "mock", "--dataset", "s9v1", "--split", "dev", "--cases", "DV-001,DV-002",
         "--run-id", "pytest-seq"],
    )  # fmt: skip
    assert (conventional.search_policy, conventional.start_investigation, loop.problems_with) == before
    manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["kind"] == "mock" and manifest["cases"] == 2 and not manifest["interrupted"]
    assert manifest["machine_probe"]["before"]["calls"] == 30
    attempts = [json.loads(line) for line in (folder / "attempts.jsonl").read_text(encoding="utf-8").splitlines()]
    assert {a["dataset_case"] for a in attempts} == {"DV-001", "DV-002"}
    for a in attempts:
        b = a["breakdown"]
        parts = b["model"] + b["retrieval"] + b["validation"] + b["write"] + b["other"]
        assert parts == pytest.approx(b["handler_total"], abs=1.0)  # every millisecond is accounted for once
        assert b["retrieval"] > 0 and a["turns"] and a["enqueued_ms"] <= a["started_ms"]
        assert a["is_mock"] and a["cost_usd"] == 0.0
        assert "ai_text" not in a["meta"]  # text is kept only when asked for
    assert manifest["keeps_ai_text"] is False
    summary = json.loads((folder / "summary.json").read_text(encoding="utf-8"))
    assert summary["quality"]["cases"] == 2
    assert "MOCK model" in (folder / "summary.md").read_text(encoding="utf-8")
    assert not (folder / "wording_drafts.jsonl").exists()  # wording drafts only on the sealed split


def test_keep_text_stores_the_ai_text_and_steps(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    folder = _run(
        monkeypatch,
        tmp_path,
        ["sequential", "--runtime", "mock", "--dataset", "s9v1", "--split", "dev", "--cases", "DV-001",
         "--run-id", "pytest-text", "--keep-text"],
    )  # fmt: skip
    assert json.loads((folder / "manifest.json").read_text(encoding="utf-8"))["keeps_ai_text"] is True
    attempts = [json.loads(line) for line in (folder / "attempts.jsonl").read_text(encoding="utf-8").splitlines()]
    meta = attempts[0]["meta"]
    assert set(meta["ai_text"]) == {"summary", "explanation", "draft_reply", "escalation_reason", "observed_facts"}
    assert meta["ai_steps"] and {st["kind"] for st in meta["ai_steps"]} <= {"model", "tool", "validation"}
    assert isinstance(meta["other_member_numbers"], list)


def test_load_mock_with_simulated_delay(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    folder = _run(
        monkeypatch,
        tmp_path,
        ["load", "--runtime", "mock", "--dataset", "s9v1", "--split", "dev", "--profile", "burst_10x_base",
         "--workers", "1", "--simulated-delay", "0.2", "--time-scale", "60", "--max-requests", "3",
         "--run-id", "pytest-load"],
    )  # fmt: skip
    manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["simulated"] and manifest["requests_sent"] == 3 and manifest["errors"] == []
    assert all(abs(s) < driver.MAX_SKEW_MS for s in manifest["release_skew_ms"])
    summary = json.loads((folder / "summary.json").read_text(encoding="utf-8"))
    assert summary["requests"] == 3 and summary["answered"] == 3
    assert "SIMULATED" in (folder / "summary.md").read_text(encoding="utf-8")


def test_stage9_clone_untouched_after_runs() -> None:
    import importlib.util

    spec = importlib.util.spec_from_file_location("pin", driver.ROOT / "scripts" / "check_stage9_pin.py")
    module = importlib.util.module_from_spec(spec)  # type: ignore[arg-type]
    spec.loader.exec_module(module)  # type: ignore[union-attr]
    assert module.check(module.CLONE)["ok"]
