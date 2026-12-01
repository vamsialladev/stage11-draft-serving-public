"""Who gets in, and when: a token bucket per caller, then a bounded queue in front of the backend's capacity.

Order of refusals (each with `Retry-After`, in whole seconds):
1. the caller is over their rate        -> 429, retry when the bucket has a token again;
2. the backend and its queue are full   -> 503, retry after the expected wait for one slot;
3. the deadline passes while waiting    -> 504, the request never reaches the backend.
Every refusal is cheap: no backend work is spent on a request that won't be served.
"""

from __future__ import annotations

import asyncio
import math
import time
from collections import deque
from collections.abc import Callable
from dataclasses import dataclass, field


class RateLimited(Exception):
    def __init__(self, retry_after_s: float) -> None:
        super().__init__("rate_limited")
        self.retry_after_s = retry_after_s


class QueueFull(Exception):
    def __init__(self, retry_after_s: float) -> None:
        super().__init__("queue_full")
        self.retry_after_s = retry_after_s


class DeadlineInQueue(Exception):
    pass


@dataclass
class TokenBucket:
    rate_per_s: float
    burst: int
    clock: Callable[[], float] = time.monotonic
    tokens: float = field(init=False)
    stamp: float = field(init=False)

    def __post_init__(self) -> None:
        self.tokens = float(self.burst)
        self.stamp = self.clock()

    def take(self) -> float:
        """0 if a token was taken; otherwise the seconds until one is free (nothing taken)."""
        now = self.clock()
        self.tokens = min(self.burst, self.tokens + (now - self.stamp) * self.rate_per_s)
        self.stamp = now
        if self.tokens >= 1:
            self.tokens -= 1
            return 0.0
        return (1 - self.tokens) / self.rate_per_s


def retry_after_header(seconds: float, floor: int, cap: int) -> str:
    return str(max(floor, min(cap, math.ceil(seconds))))


class Admission:
    """`max_in_flight` slots and `max_queue` waiting places. Tracks recent service times to estimate a wait."""

    def __init__(self, max_in_flight: int, max_queue: int, clock: Callable[[], float] = time.monotonic) -> None:
        self.max_in_flight, self.max_queue, self.clock = max_in_flight, max_queue, clock
        self.in_flight = 0
        self.waiting = 0
        self._cond = asyncio.Condition()
        self._service: deque[float] = deque(maxlen=50)
        self.peak_waiting = 0

    def record_service(self, seconds: float) -> None:
        self._service.append(seconds)

    def expected_wait_s(self) -> float:
        typical = sorted(self._service)[len(self._service) // 2] if self._service else 5.0
        return typical * (self.waiting + 1) / max(self.max_in_flight, 1)

    async def acquire(self, deadline: float) -> float:
        """Waits for a slot; returns the seconds spent queued. Raises QueueFull or DeadlineInQueue."""
        start = self.clock()
        async with self._cond:
            if self.in_flight < self.max_in_flight and self.waiting == 0:
                self.in_flight += 1
                return 0.0
            if self.waiting >= self.max_queue:
                raise QueueFull(self.expected_wait_s())
            self.waiting += 1
            self.peak_waiting = max(self.peak_waiting, self.waiting)
            try:
                while self.in_flight >= self.max_in_flight:
                    remaining = deadline - self.clock()
                    if remaining <= 0:
                        raise DeadlineInQueue()
                    try:
                        await asyncio.wait_for(self._cond.wait(), timeout=remaining)
                    except TimeoutError as exc:
                        raise DeadlineInQueue() from exc
                self.in_flight += 1
                return self.clock() - start
            finally:
                self.waiting -= 1

    async def release(self) -> None:
        async with self._cond:
            self.in_flight -= 1
            self._cond.notify(1)
