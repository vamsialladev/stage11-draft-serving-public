"""Timing: unions, breakdowns, wrappers, and the module patches that must always be restored (D-005)."""

from __future__ import annotations

import threading
from types import SimpleNamespace

import pytest

from s11 import timing
from s11.stats import nearest_rank, summary


def test_union_counts_overlap_once() -> None:
    assert timing.union_seconds([(0, 2), (1, 3), (5, 6)]) == pytest.approx(4.0)
    assert timing.union_seconds([]) == 0.0
    assert timing.union_seconds([(0, 1), (1, 2)]) == pytest.approx(2.0)


def test_breakdown_parallel_reads_and_other() -> None:
    intervals = [
        timing.Interval("model", "complete", 0.0, 1.0),
        timing.Interval("retrieval", "get_stay", 1.0, 2.0),
        timing.Interval("retrieval", "get_ledger", 1.5, 2.5),  # ran beside get_stay
        timing.Interval("validation", "problems_with", 3.0, 3.1),
    ]
    out = timing.breakdown_ms(intervals, 0.0, 4.0)
    assert out["model"] == 1000.0
    assert out["retrieval"] == 1500.0  # not 2000: the overlap counts once
    assert out["validation"] == 100.0
    assert out["other"] == pytest.approx(1400.0)
    assert out["handler_total"] == 4000.0


def test_breakdown_clips_to_the_window() -> None:
    out = timing.breakdown_ms([timing.Interval("model", "c", -1.0, 1.0)], 0.0, 2.0)
    assert out["model"] == 1000.0
    assert out["other"] == 1000.0


class _Model:
    name, model_id, is_mock = "fake", "fake-1", True

    def __init__(self, fail: Exception | None = None) -> None:
        self.fail = fail

    def complete(self, *_args: object) -> object:
        if self.fail:
            raise self.fail
        return SimpleNamespace(stop_reason="end_turn", usage=SimpleNamespace(input_tokens=7, output_tokens=3))

    def read_image(self, *_args: object) -> tuple[dict, object]:
        return {}, SimpleNamespace(input_tokens=1, output_tokens=1)


def test_timed_provider_records_turns_without_content() -> None:
    recorder = timing.Recorder()
    timed = timing.TimedProvider(_Model(), recorder)
    timed.complete("system text", ["a message"], [], 10, 1.0)
    assert [(t.stop_reason, t.input_tokens, t.output_tokens) for t in recorder.turns] == [("end_turn", 7, 3)]
    assert [i.kind for i in recorder.intervals] == ["model"]
    assert "system text" not in repr(recorder)


def test_timed_provider_keeps_only_a_short_status_word_on_errors() -> None:
    from app.ports.model_provider import ProviderUnavailable

    recorder = timing.Recorder()
    timed = timing.TimedProvider(_Model(ProviderUnavailable("RateLimitError")), recorder)
    with pytest.raises(ProviderUnavailable):
        timed.complete("s", [], [], 10, 1.0)
    assert recorder.turns[0].error == "ProviderUnavailable:RateLimitError"
    other = timing.TimedProvider(_Model(ValueError("a secret-looking message")), timing.Recorder())
    with pytest.raises(ValueError, match="secret"):
        other.complete("s", [], [], 10, 1.0)
    assert other.recorder.turns[0].error == "ValueError"


def test_timed_systems_kinds() -> None:
    recorder = timing.Recorder()
    inner = SimpleNamespace(get_member=lambda n: n, submit_adjustment=lambda *a: "ok", base_url="http://mock")
    systems = timing.TimedSystems(inner, recorder)
    assert systems.get_member("GR-1") == "GR-1"
    assert systems.submit_adjustment("x") == "ok"
    assert systems.base_url == "http://mock"
    assert [(i.kind, i.name) for i in recorder.intervals] == [
        ("retrieval", "get_member"),
        ("write", "submit_adjustment"),
    ]


def test_patches_are_restored_even_after_an_error() -> None:
    from app.ai import loop
    from app.services import conventional

    before = (conventional.search_policy, conventional.start_investigation, loop.problems_with)
    with pytest.raises(RuntimeError), timing.installed():
        assert conventional.search_policy is not before[0]
        raise RuntimeError("boom")
    assert (conventional.search_policy, conventional.start_investigation, loop.problems_with) == before


def test_policy_search_is_attributed_by_engine_and_validation_by_thread(monkeypatch: pytest.MonkeyPatch) -> None:
    from app.ai import loop
    from app.services import conventional

    monkeypatch.setattr(conventional, "search_policy", lambda s, *a, **k: ["excerpt"])
    monkeypatch.setattr(loop, "problems_with", lambda *a, **k: [])
    engine = object()
    session = SimpleNamespace(get_bind=lambda: engine)
    mine, other = timing.Recorder(), timing.Recorder()
    timing.register(mine, engine)
    try:
        with timing.installed():
            result: list = []
            # tool reads run in a pool thread: found through the session's engine, not the thread
            worker = threading.Thread(target=lambda: result.append(conventional.search_policy(session, "q")))
            worker.start()
            worker.join()
            assert loop.problems_with("proposal") == []
            timing.register(other, object())  # another world on another engine doesn't steal this one's searches
            timing._by_thread.recorder = mine
            conventional.search_policy(session, "q2")
    finally:
        timing.unregister(engine)
    assert [i.name for i in mine.intervals] == ["search_policy", "problems_with", "search_policy"]
    assert mine.validations and mine.validations[0][1] is True
    assert other.intervals == []


def test_nearest_rank() -> None:
    values = list(range(1, 101))
    assert nearest_rank(values, 0.95) == 95
    assert nearest_rank(values, 0.5) == 50
    assert nearest_rank([3.0], 0.99) == 3.0
    assert nearest_rank([], 0.5) is None
    assert summary([1.0, 2.0])["n"] == 2
