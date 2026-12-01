"""The spend guard: caps hold before money moves, across threads, and mock runs never touch the ledger."""

from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

import pytest
from app.ports.model_provider import ProviderUnavailable

from s11.spend import Budget, SpendGuard, read_entries


class _Price:
    """$1 per million input and output tokens, rounded up to a micro-dollar like Stage 9's."""

    def cost_microusd(self, input_tokens: int, output_tokens: int) -> int:
        return input_tokens + output_tokens


class _Model:
    name, model_id = "fake", "fake-1"

    def __init__(self, is_mock: bool = False) -> None:
        self.is_mock, self.calls = is_mock, 0

    def complete(self, *_args: object) -> object:
        self.calls += 1
        return SimpleNamespace(usage=SimpleNamespace(input_tokens=1000, output_tokens=500))


def _guard(tmp_path: Path, limit: float, **kw: float) -> tuple[SpendGuard, _Model, Budget]:
    budget = Budget("run-1", limit, ledger=tmp_path / "ledger.jsonl", **kw)
    model = _Model()
    return SpendGuard(model, _Price(), budget, max_output_tokens=2000), model, budget


def test_a_call_is_recorded_after_it_happens(tmp_path: Path) -> None:
    guard, model, budget = _guard(tmp_path, 1.0)
    guard.complete("s", [], [], 2000, 1.0)
    rows = read_entries(tmp_path / "ledger.jsonl")
    assert model.calls == 1
    assert rows[0]["cost_usd"] == pytest.approx(0.0015)
    assert rows[0]["kind"] == "api" and rows[0]["run_id"] == "run-1"
    assert budget.run == pytest.approx(0.0015) and budget.reserved == pytest.approx(0.0)


def test_no_call_when_the_worst_case_could_pass_the_run_limit(tmp_path: Path) -> None:
    guard, model, budget = _guard(tmp_path, 0.03)  # worst case: 30,000 in + 2,000 out = $0.032
    with pytest.raises(ProviderUnavailable, match="spend_cap:run"):
        guard.complete("s", [], [], 2000, 1.0)
    assert model.calls == 0
    assert budget.stopped
    assert not (tmp_path / "ledger.jsonl").exists()


def test_the_stage_cap_counts_earlier_spend(tmp_path: Path) -> None:
    ledger = tmp_path / "ledger.jsonl"
    ledger.write_text(json.dumps({"kind": "api", "run_id": "old", "cost_usd": 9.99}) + "\n", encoding="utf-8")
    budget = Budget("run-2", 5.0, ledger=ledger)
    guard = SpendGuard(_Model(), _Price(), budget, 2000)
    with pytest.raises(ProviderUnavailable, match="spend_cap:API cap"):
        guard.complete("s", [], [], 2000, 1.0)


def test_calls_in_flight_are_reserved(tmp_path: Path) -> None:
    budget = Budget("run-3", 0.05, ledger=tmp_path / "ledger.jsonl")
    budget.reserve(0.032)  # one call in flight
    with pytest.raises(ProviderUnavailable):
        budget.reserve(0.032)  # a second can't pass the limit together with the first
    budget.release(0.032)
    budget.reserve(0.032)


def test_a_run_id_is_used_once(tmp_path: Path) -> None:
    ledger = tmp_path / "ledger.jsonl"
    ledger.write_text(json.dumps({"kind": "api", "run_id": "run-1", "cost_usd": 0.1}) + "\n", encoding="utf-8")
    with pytest.raises(ValueError, match="new run ID"):
        Budget("run-1", 1.0, ledger=ledger)


def test_warning_at_80_percent_of_the_api_cap(tmp_path: Path) -> None:
    ledger = tmp_path / "ledger.jsonl"
    ledger.write_text(json.dumps({"kind": "api", "run_id": "old", "cost_usd": 7.99}) + "\n", encoding="utf-8")
    budget = Budget("run-4", 1.0, ledger=ledger)
    budget.reserve(0.032)
    assert budget.warned


def test_mock_models_pass_straight_through(tmp_path: Path) -> None:
    budget = Budget("run-5", 0.0001, ledger=tmp_path / "ledger.jsonl")
    model = _Model(is_mock=True)
    SpendGuard(model, None, budget, 2000).complete("s", [], [], 2000, 1.0)
    assert model.calls == 1
    assert not (tmp_path / "ledger.jsonl").exists()


def test_a_failed_call_releases_its_reservation(tmp_path: Path) -> None:
    budget = Budget("run-6", 1.0, ledger=tmp_path / "ledger.jsonl")

    class _Failing(_Model):
        def complete(self, *_args: object) -> object:
            raise ProviderUnavailable("APITimeoutError")

    with pytest.raises(ProviderUnavailable):
        SpendGuard(_Failing(), _Price(), budget, 2000).complete("s", [], [], 2000, 1.0)
    assert budget.reserved == pytest.approx(0.0)
    assert budget.run == 0.0
