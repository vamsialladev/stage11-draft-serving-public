"""Per-request timing for the draft step (D-005; docs/metrics-audit.md section 6).

A `Recorder` belongs to one worker thread's world. Everything that happens while that worker runs an investigation
lands on it as an interval of a kind:

- `model`: one provider call (`TimedProvider`);
- `retrieval`: one customer-system read (`TimedSystems`) or one policy search (wrapped at its module attribute);
- `validation`: one `problems_with` call.

The breakdown of a request is the union of each kind's intervals inside the handler window, so parallel tool reads
are never counted twice; `other` is the handler time not covered by any kind. Durations use `perf_counter`; stamps
use UTC with milliseconds. No content is ever recorded: names, times, token counts and stop reasons only.
"""

from __future__ import annotations

import threading
import time
from collections.abc import Callable, Iterable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

KINDS = ("model", "retrieval", "validation", "write")  # an investigation should never write; shown if it does
WRITE_PREFIXES = ("submit", "post", "create", "update", "delete", "reverse")


def error_label(exc: BaseException) -> str:
    """The exception's type, plus the short status word Stage 9 puts in its provider errors (`RateLimitError`,
    `status_529`, `circuit open`, `spend_cap:run`). Never any other message text, which could quote a request."""
    name = type(exc).__name__
    if name in ("ProviderUnavailable", "ProviderRejected"):
        detail = str(exc)
        if "circuit open" in detail:
            detail = "circuit_open"
        return f"{name}:{detail[:32]}"
    return name


def utc_ms() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"


@dataclass(frozen=True)
class Interval:
    kind: str
    name: str
    start: float
    end: float


@dataclass
class Turn:
    start: float
    end: float
    stop_reason: str
    input_tokens: int
    output_tokens: int
    error: str | None = None


@dataclass
class Recorder:
    clock: Callable[[], float] = time.perf_counter
    intervals: list[Interval] = field(default_factory=list)
    turns: list[Turn] = field(default_factory=list)
    validations: list[tuple[float, bool]] = field(default_factory=list)  # (end time, passed)
    marks: dict[str, float] = field(default_factory=dict)
    _lock: threading.Lock = field(default_factory=threading.Lock, repr=False)

    def add(self, kind: str, name: str, start: float, end: float) -> None:
        with self._lock:
            self.intervals.append(Interval(kind, name, start, end))

    @contextmanager
    def span(self, kind: str, name: str) -> Iterator[None]:
        start = self.clock()
        try:
            yield
        finally:
            self.add(kind, name, start, self.clock())

    def mark(self, name: str) -> float:
        now = self.clock()
        with self._lock:
            self.marks[name] = now
        return now

    def window(self, start: float, end: float) -> tuple[list[Interval], list[Turn], list[tuple[float, bool]]]:
        with self._lock:
            return (
                [i for i in self.intervals if i.start >= start and i.end <= end],
                [t for t in self.turns if t.start >= start and t.end <= end],
                [v for v in self.validations if start <= v[0] <= end],
            )


def union_seconds(spans: Iterable[tuple[float, float]]) -> float:
    total, current_start, current_end = 0.0, None, None
    for start, end in sorted(spans):
        if current_end is None or start > current_end:
            if current_end is not None:
                total += current_end - current_start  # type: ignore[operator]
            current_start, current_end = start, end
        else:
            current_end = max(current_end, end)
    if current_end is not None:
        total += current_end - current_start  # type: ignore[operator]
    return total


def breakdown_ms(intervals: list[Interval], start: float, end: float) -> dict[str, float]:
    """Milliseconds per kind inside [start, end], plus `other`. Kinds can't overlap each other in this loop (a model
    call and a tool read never run at once), so `other` = window minus the union of everything."""
    clipped = [(max(i.start, start), min(i.end, end), i.kind) for i in intervals if i.end > start and i.start < end]
    out = {kind: round(union_seconds((a, b) for a, b, k in clipped if k == kind) * 1000, 1) for kind in KINDS}
    covered = union_seconds((a, b) for a, b, _k in clipped)
    out["other"] = round(max(end - start - covered, 0.0) * 1000, 1)
    out["handler_total"] = round((end - start) * 1000, 1)
    return out


# ---------------------------------------------------------------- wrappers around what Stage 9 injects


class TimedProvider:
    """Wraps any `ModelProvider` (Stage 9's port). Records each call's interval, tokens and stop reason."""

    def __init__(self, inner: Any, recorder: Recorder) -> None:
        self.inner, self.recorder = inner, recorder
        self.name, self.model_id, self.is_mock = inner.name, inner.model_id, inner.is_mock

    def complete(self, system: str, messages: Any, tools: Any, max_tokens: int, timeout_seconds: float) -> Any:
        start = self.recorder.clock()
        try:
            turn = self.inner.complete(system, messages, tools, max_tokens, timeout_seconds)
        except Exception as exc:
            end = self.recorder.clock()
            self.recorder.add("model", "complete", start, end)
            with self.recorder._lock:
                self.recorder.turns.append(Turn(start, end, "error", 0, 0, error_label(exc)))
            raise
        end = self.recorder.clock()
        self.recorder.add("model", "complete", start, end)
        with self.recorder._lock:
            self.recorder.turns.append(
                Turn(start, end, str(turn.stop_reason), turn.usage.input_tokens, turn.usage.output_tokens)
            )
        return turn

    def read_image(self, media_type: str, content: bytes, timeout_seconds: float) -> Any:
        with self.recorder.span("model", "read_image"):
            return self.inner.read_image(media_type, content, timeout_seconds)

    def __getattr__(self, name: str) -> Any:  # e.g. a spend guard's `stopped` flag
        return getattr(self.inner, name)


class TimedSystems:
    """Wraps a `CustomerSystems` adapter: every read is a `retrieval` interval, every write a `write` interval."""

    def __init__(self, inner: Any, recorder: Recorder) -> None:
        self._inner, self._recorder = inner, recorder

    def __getattr__(self, name: str) -> Any:
        attr = getattr(self._inner, name)
        if not callable(attr) or name.startswith("_"):
            return attr
        kind = "write" if name.startswith(WRITE_PREFIXES) else "retrieval"

        def timed(*args: Any, **kwargs: Any) -> Any:
            with self._recorder.span(kind, name):
                return attr(*args, **kwargs)

        return timed


def timed_factory(factory: Callable[..., Any], recorder: Recorder) -> Callable[..., Any]:
    def make(*args: Any, **kwargs: Any) -> Any:
        return TimedSystems(factory(*args, **kwargs), recorder)

    return make


# ---------------------------------------------------------------- module-attribute wrappers (installed per run)

_by_engine: dict[int, Recorder] = {}
_by_thread = threading.local()
_registry_lock = threading.Lock()


def register(recorder: Recorder, engine: Any) -> None:
    """Bind a recorder to a world's database engine (policy searches find it from their session) and to this thread
    (validation runs in the worker's own thread)."""
    with _registry_lock:
        _by_engine[id(engine)] = recorder
    _by_thread.recorder = recorder


def unregister(engine: Any) -> None:
    with _registry_lock:
        _by_engine.pop(id(engine), None)
    _by_thread.recorder = None


def _recorder_for_session(s: Any) -> Recorder | None:
    try:
        bind = s.get_bind()
    except Exception:  # noqa: BLE001  (no bind: nothing to attribute)
        return None
    with _registry_lock:
        return _by_engine.get(id(bind))


def _thread_recorder() -> Recorder | None:
    return getattr(_by_thread, "recorder", None)


@contextmanager
def installed() -> Iterator[None]:
    """Wrap `search_policy`, `start_investigation` and `problems_with` at their module attributes for the length of
    a run, and restore the originals after, even on error. Stage 9's files never change."""
    from app.ai import loop as loop_module
    from app.services import conventional

    original_search = conventional.search_policy
    original_start = conventional.start_investigation
    original_problems = loop_module.problems_with

    def search_policy(s: Any, *args: Any, **kwargs: Any) -> Any:
        recorder = _recorder_for_session(s)
        if recorder is None:
            return original_search(s, *args, **kwargs)
        with recorder.span("retrieval", "search_policy"):
            return original_search(s, *args, **kwargs)

    def start_investigation(s: Any, who: Any, case: Any) -> Any:
        recorder = _thread_recorder()
        if recorder is not None:
            recorder.mark(f"enqueue:{case.id}")
        return original_start(s, who, case)

    def problems_with(*args: Any, **kwargs: Any) -> Any:
        recorder = _thread_recorder()
        if recorder is None:
            return original_problems(*args, **kwargs)
        start = recorder.clock()
        problems = original_problems(*args, **kwargs)
        end = recorder.clock()
        recorder.add("validation", "problems_with", start, end)
        with recorder._lock:
            recorder.validations.append((end, not problems))
        return problems

    conventional.search_policy = search_policy
    conventional.start_investigation = start_investigation
    loop_module.problems_with = problems_with
    try:
        yield
    finally:
        conventional.search_policy = original_search
        conventional.start_investigation = original_start
        loop_module.problems_with = original_problems
