"""Stage 11's spend guard: the owner's caps, enforced before every paid call (docs/spend.md).

The pattern is Stage 9's (`evaluations/spend.py`, `evaluations/live_model.py`): an append-only ledger that is never
reset, and a check of the most a call could cost before it's made. Two additions for Stage 11: calls already in flight
are reserved, so parallel requests can't pass a cap together; and the caps are the stage's (API $10, total $60) plus a
per-run limit the owner approves.

When there's no room, the call never happens: the guard raises `ProviderUnavailable`, which the loop turns into the
rules fallback, and sets `stopped`, so the driver sends no more requests and marks the run interrupted. An interrupted
run is never extrapolated. List prices only: the provider's console is the record of what was charged.

Totals are read from the ledger once and then kept in memory, so the guard adds microseconds, not file reads, to a
request. The guard sits outside the timed model call, so its time is never counted as model time.
"""

from __future__ import annotations

import json
import multiprocessing
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from s11.paths import LEDGER
from s11.timing import utc_ms

API_CAP_USD = 10.0
TOTAL_CAP_USD = 60.0
WARN_SHARE = 0.80
WORST_INPUT_TOKENS = 30_000  # Stage 9's figure: past the context limit plus the largest tool results
KINDS = ("api", "gpu")


@dataclass(frozen=True)
class Entry:
    kind: str
    run_id: str
    model: str
    input_tokens: int
    output_tokens: int
    cost_usd: float
    at_utc: str


def read_entries(path: Path = LEDGER) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def cost_usd(price: Any, input_tokens: int, output_tokens: int) -> float:
    """Stage 9's price rule (rounded up to a micro-dollar), in dollars."""
    return price.cost_microusd(input_tokens, output_tokens) / 1_000_000


class Budget:
    """Shared by every worker of a run: threads, or worker processes (it's handed to each process when it starts,
    and its lock and totals live in shared memory, so a cap holds across processes)."""

    def __init__(
        self,
        run_id: str,
        run_limit_usd: float,
        *,
        ledger: Path = LEDGER,
        api_cap_usd: float = API_CAP_USD,
        total_cap_usd: float = TOTAL_CAP_USD,
    ) -> None:
        self.run_id, self.run_limit_usd, self.path = run_id, run_limit_usd, ledger
        self.api_cap_usd, self.total_cap_usd = api_cap_usd, total_cap_usd
        rows = read_entries(ledger)
        if any(r["run_id"] == run_id for r in rows):
            raise ValueError(f"run {run_id} already has spend in the ledger: a re-run gets a new run ID")
        ctx = multiprocessing.get_context("spawn")
        self._lock = ctx.Lock()
        self._api = ctx.Value("d", sum(float(r["cost_usd"]) for r in rows if r["kind"] == "api"), lock=False)
        self._total = ctx.Value("d", sum(float(r["cost_usd"]) for r in rows), lock=False)
        self._run = ctx.Value("d", 0.0, lock=False)
        self._reserved = ctx.Value("d", 0.0, lock=False)
        self._calls = ctx.Value("i", 0, lock=False)
        self._stopped = ctx.Value("b", 0, lock=False)
        self._warned = ctx.Value("b", 0, lock=False)

    api = property(lambda self: self._api.value)
    total = property(lambda self: self._total.value)
    run = property(lambda self: self._run.value)
    reserved = property(lambda self: self._reserved.value)
    calls = property(lambda self: self._calls.value)
    stopped = property(lambda self: bool(self._stopped.value))
    warned = property(lambda self: bool(self._warned.value))

    def reserve(self, worst: float) -> None:
        from app.ports.model_provider import ProviderUnavailable

        with self._lock:
            reserved = self._reserved.value
            checks = (
                ("run", self._run.value, self.run_limit_usd),
                ("API cap", self._api.value, self.api_cap_usd),
                ("total cap", self._total.value, self.total_cap_usd),
            )
            for label, spent, cap in checks:
                if spent + reserved + worst > cap:
                    self._stopped.value = 1
                    raise ProviderUnavailable(f"spend_cap:{label}")
            if self._api.value + reserved + worst > WARN_SHARE * self.api_cap_usd:
                self._warned.value = 1
            self._reserved.value = reserved + worst

    def settle(self, worst: float, model: str, input_tokens: int, output_tokens: int, price: Any) -> None:
        cost = cost_usd(price, input_tokens, output_tokens)
        entry = Entry("api", self.run_id, model, input_tokens, output_tokens, cost, utc_ms())
        with self._lock:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with self.path.open("a", encoding="utf-8", newline="\n") as out:
                out.write(json.dumps(asdict(entry), sort_keys=True) + "\n")
            self._reserved.value -= worst
            self._api.value += cost
            self._total.value += cost
            self._run.value += cost
            self._calls.value += 1

    def release(self, worst: float) -> None:
        with self._lock:
            self._reserved.value -= worst


class SpendGuard:
    """Wraps a provider for one worker thread. Mock providers pass straight through and spend nothing."""

    def __init__(self, inner: Any, price: Any, budget: Budget, max_output_tokens: int) -> None:
        self.inner, self.price, self.budget, self.max_output_tokens = inner, price, budget, max_output_tokens
        self.name, self.model_id, self.is_mock = inner.name, inner.model_id, inner.is_mock

    @property
    def stopped(self) -> bool:  # read by Stage 9's journey as "interrupted"
        return self.budget.stopped

    def _worst(self, output_tokens: int) -> float:
        return cost_usd(self.price, WORST_INPUT_TOKENS, output_tokens)

    def complete(self, system: str, messages: Any, tools: Any, max_tokens: int, timeout_seconds: float) -> Any:
        if self.is_mock:
            return self.inner.complete(system, messages, tools, max_tokens, timeout_seconds)
        worst = self._worst(max_tokens)
        self.budget.reserve(worst)
        try:
            turn = self.inner.complete(system, messages, tools, max_tokens, timeout_seconds)
        except Exception:
            # A failed call may still be billed; the provider's console is the record. Nothing known to log here.
            self.budget.release(worst)
            raise
        self.budget.settle(worst, self.model_id, turn.usage.input_tokens, turn.usage.output_tokens, self.price)
        return turn

    def read_image(self, media_type: str, content: bytes, timeout_seconds: float) -> Any:
        if self.is_mock:
            return self.inner.read_image(media_type, content, timeout_seconds)
        worst = self._worst(1_000)
        self.budget.reserve(worst)
        try:
            fields, usage = self.inner.read_image(media_type, content, timeout_seconds)
        except Exception:
            self.budget.release(worst)
            raise
        self.budget.settle(worst, self.model_id, usage.input_tokens, usage.output_tokens, self.price)
        return fields, usage
