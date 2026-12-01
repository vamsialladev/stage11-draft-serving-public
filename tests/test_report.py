"""The report folds attempts into requests the way docs/metrics-audit.md section 6 says, and drops nobody."""

from __future__ import annotations

from bench import report


def _attempt(
    case: str,
    job: int,
    start: float,
    end: float,
    *,
    draft: bool = True,
    arrival: float | None = None,
    enqueued: float | None = None,
    error: str | None = None,
) -> dict:
    return {
        "dataset_case": case, "job_id": job, "started_ms": start, "ended_ms": end, "arrival_ms": arrival,
        "enqueued_ms": enqueued, "error": error, "draft": draft, "breakdown": {"model": 100.0, "retrieval": 50.0},
        "turns": [{"e2e_ms": 100.0, "error": None, "in": 1, "out": 1}], "ai_turns": 1, "stop_reason": "x",
        "fallback": None if draft else "invalid_result", "cost_usd": 0.001, "other_member_numbers": 0, "calls": {},
    }  # fmt: skip


def test_sequential_uses_the_first_investigation_of_each_case() -> None:
    attempts = [
        _attempt("A", 1, 10.0, 1010.0, enqueued=5.0),
        _attempt("A", 7, 5000.0, 9000.0, enqueued=4990.0),  # a later investigation after the member replied
        _attempt("B", 2, 2000.0, 2500.0, enqueued=1990.0, draft=False),
    ]
    rows = report.first_investigations({"mode": "sequential"}, attempts, [])
    by_case = {r["dataset_case"]: r for r in rows}
    assert by_case["A"]["time_to_result_ms"] == 1005.0  # from the queueing, not the handler start
    assert by_case["A"]["queue_ms"] == 5.0
    assert by_case["B"]["draft"] is False  # kept, counted as no draft


def test_load_matches_by_arrival_and_keeps_retries_together() -> None:
    attempts = [
        _attempt("A", 1, 100.0, 200.0, arrival=50.0, error="Retry"),
        _attempt("A", 1, 300.0, 900.0, arrival=50.0),
        _attempt("A", 9, 2000.0, 2600.0, arrival=1900.0),  # the same case again, a later request
    ]
    requests = [{"dataset_case": "A", "arrival_ms": 50.0}, {"dataset_case": "A", "arrival_ms": 1900.0},
                {"dataset_case": "C", "arrival_ms": 3000.0}]  # fmt: skip
    rows = report.first_investigations({"mode": "load"}, attempts, requests)
    assert rows[0]["time_to_result_ms"] == 850.0 and rows[0]["attempts"] == 2
    assert rows[0]["breakdown"]["model"] == 200.0
    assert rows[1]["time_to_result_ms"] == 700.0
    assert rows[2] == {"dataset_case": "C", "answered": False, "draft": False}  # no attempt: still in the count
