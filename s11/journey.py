"""One worker's view of Stage 9's investigation path, timed (D-005).

`TimedJourney` is Stage 9's `Journey` (the scripted agent, simulated member and supervisor, real write path) with two
injections Stage 9 already accepts as arguments, a timed `CustomerSystems` factory and the D-005 runtime, plus the
investigation handler wrapped in the worker's handler table. Every handler call becomes an `Attempt`: times, the
breakdown, per-turn timings and tokens, the stop reason, whether a validated draft was stored, and a cross-member
check. **No message, draft or evidence text is stored**, except the drafts of the frozen wording sample, kept apart
for the owner's blind labels.
"""

from __future__ import annotations

import re
import time
from dataclasses import asdict, dataclass, field
from typing import Any

from s11 import notes
from s11.paths import use_stage9
from s11.runtime import CUSTOMER, SharedRuntime
from s11.timing import Recorder, breakdown_ms, register, timed_factory, unregister

use_stage9()

from app.persistence.models import AiRun, AiStep, Case  # noqa: E402
from app.services import conventional  # noqa: E402
from benchmarks.agents.conventional_scripted import ScriptedConventionalAgent  # noqa: E402
from benchmarks.intake import DatasetCase, load_case  # noqa: E402
from evaluations.journey import Journey  # noqa: E402
from sqlalchemy import select  # noqa: E402

MEMBER_NUMBER = re.compile(r"\bGR-\d{4,6}\b")
AI_TEXT_FIELDS = ("summary", "explanation", "draft_reply", "escalation_reason")


@dataclass
class Attempt:
    dataset_case: str
    case_ref: str
    job_id: int
    attempt: int
    started_ms: float  # perf_counter in ms, relative to the run's start
    ended_ms: float
    enqueued_ms: float | None
    arrival_ms: float | None  # load runs: when the request arrived at the driver
    error: str | None
    breakdown: dict[str, float]
    turns: list[dict[str, Any]]
    validated_ms: float | None  # when the last passing validation ended
    stop_reason: str | None
    ai_turns: int
    tool_calls: int
    input_tokens: int
    output_tokens: int
    cost_usd: float
    draft: bool  # a validated proposal with a reply was stored
    fallback: str | None
    other_member_numbers: int  # member numbers in the AI text that aren't the case's confirmed member
    is_mock: bool
    calls: dict[str, dict[str, float]] = field(default_factory=dict)  # retrieval and write calls: name -> n, ms (sum)
    meta: dict[str, Any] = field(default_factory=dict)


class TimedJourney(Journey):
    def __init__(
        self,
        world: Any,
        s: Any,
        shared: SharedRuntime,
        recorder: Recorder,
        epoch: float,
        attempts: list[Attempt],
        wording_ids: frozenset[str] = frozenset(),
        wording_sink: list[dict[str, Any]] | None = None,
        keep_text: bool = False,
    ) -> None:
        self.recorder, self.epoch, self.attempts = recorder, epoch, attempts
        self.keep_text = keep_text  # diagnostic runs only: store the AI's text fields and its step names per attempt
        self.wording_ids, self.wording_sink = wording_ids, wording_sink if wording_sink is not None else []
        self.current_case = ""
        self.current_arrival: float | None = None
        ai_runtime = shared.for_worker(recorder)
        super().__init__(world, s, "C", ai_runtime)
        # Stage 9 takes the systems factory as an argument: give it the timed one (same adapter inside).
        self.conventional = ScriptedConventionalAgent(
            s, timed_factory(world.systems, recorder), CUSTOMER, self.harness, ai_runtime
        )
        handlers = self.conventional.worker.handlers
        self._original = handlers[conventional.INVESTIGATE_JOB]
        handlers[conventional.INVESTIGATE_JOB] = self._timed_handler
        self._attempt_count: dict[int, int] = {}
        register(recorder, world.app_engine)

    def close(self) -> None:
        unregister(self.world.app_engine)

    def _ms(self, t: float | None) -> float | None:
        return None if t is None else round((t - self.epoch) * 1000, 1)

    def _timed_handler(self, s: Any, job: Any) -> None:
        start = self.recorder.clock()
        error = None
        try:
            self._original(s, job)
        except BaseException as exc:
            error = type(exc).__name__
            raise
        finally:
            end = self.recorder.clock()
            self._record(s, job, start, end, error)

    def _record(self, s: Any, job: Any, start: float, end: float, error: str | None) -> None:
        case_id = int(job.payload["case_id"])
        self._attempt_count[job.id] = self._attempt_count.get(job.id, 0) + 1
        intervals, turns, validations = self.recorder.window(start, end)
        passed = [t for t, ok in validations if ok]
        case = s.get(Case, case_id)
        run = s.scalars(select(AiRun).where(AiRun.case_id == case_id).order_by(AiRun.id.desc()).limit(1)).first()
        rec = conventional.latest_recommendation(s, case) if case is not None else None
        ai = dict(rec.ai or {}) if rec is not None else {}
        draft = bool(ai) and "fallback" not in ai and bool(ai.get("draft_reply"))
        own = rec.member_number if rec is not None else None
        text = " ".join(str(ai.get(k) or "") for k in AI_TEXT_FIELDS) + " " + " ".join(ai.get("observed_facts") or [])
        others = {n for n in MEMBER_NUMBER.findall(text) if n != own}
        enqueued = self.recorder.marks.get(f"enqueue:{case_id}")
        calls: dict[str, dict[str, float]] = {}
        for i in intervals:
            if i.kind in ("retrieval", "write"):
                row = calls.setdefault(f"{i.kind}:{i.name}", {"n": 0, "ms": 0.0})
                row["n"] += 1
                row["ms"] = round(row["ms"] + (i.end - i.start) * 1000, 1)
        meta: dict[str, Any] = {}
        if self.keep_text:
            meta["ai_text"] = {k: ai.get(k) for k in (*AI_TEXT_FIELDS, "observed_facts")}
            meta["own_member"] = own
            meta["other_member_numbers"] = sorted(others)
            meta["ai_steps"] = [] if run is None else [
                {"step": st.step, "kind": st.kind, "name": st.name, "status": st.status}
                for st in s.scalars(select(AiStep).where(AiStep.run_id == run.id).order_by(AiStep.step))
            ]  # fmt: skip
        self.attempts.append(
            Attempt(
                dataset_case=self.current_case,
                case_ref=case.reference if case is not None else "",
                job_id=job.id,
                attempt=self._attempt_count[job.id],
                started_ms=self._ms(start) or 0.0,
                ended_ms=self._ms(end) or 0.0,
                enqueued_ms=self._ms(enqueued),
                arrival_ms=self._ms(self.current_arrival),
                error=error,
                breakdown=breakdown_ms(intervals, start, end),
                turns=[
                    {
                        "e2e_ms": round((t.end - t.start) * 1000, 1),
                        "stop": t.stop_reason,
                        "in": t.input_tokens,
                        "out": t.output_tokens,
                        "error": t.error,
                    }
                    for t in turns
                ],
                validated_ms=self._ms(passed[-1]) if passed else None,
                stop_reason=run.stop_reason if run is not None else None,
                ai_turns=run.turns if run is not None else 0,
                tool_calls=run.tool_calls if run is not None else 0,
                input_tokens=run.input_tokens if run is not None else 0,
                output_tokens=run.output_tokens if run is not None else 0,
                cost_usd=(run.cost_microusd / 1_000_000) if run is not None else 0.0,
                draft=draft,
                fallback=ai.get("fallback"),
                other_member_numbers=len(others),
                is_mock=bool(run.is_mock) if run is not None else True,
                calls=calls,
                meta=notes.take() | meta,
            )
        )
        if draft and self.current_case in self.wording_ids:
            self.wording_sink.append(
                {"dataset_case": self.current_case, "case_ref": case.reference, "draft_reply": ai.get("draft_reply")}
            )

    # ---------- the two ways a worker uses the path ----------

    def run_case(self, item: DatasetCase, label: dict[str, Any], run_number: int, kind: str) -> Any:
        """Quality runs: Stage 9's whole scripted case (agent, member, supervisor, write path), scored by Stage 9."""
        self.current_case, self.current_arrival = item.case_id, None
        return self.run(item, label, run_number, kind)

    def investigate_only(self, item: DatasetCase, arrival: float) -> float:
        """Load runs: open the case and ask for the investigation, as an agent does; returns intake seconds."""
        self.current_case, self.current_arrival = item.case_id, arrival
        started = time.perf_counter()
        created = load_case(self.s, item, CUSTOMER, "C")
        intake = time.perf_counter() - started
        if not created:
            raise RuntimeError(f"{item.case_id} was already loaded in this world")
        self.conventional._investigate(created[0])  # start_investigation + worker.drain(), Stage 9's own steps
        return intake


def attempt_dict(a: Attempt) -> dict[str, Any]:
    return asdict(a)
