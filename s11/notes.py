"""Small per-thread notes an arm leaves during one investigation (its route, cache hits), picked up by the journey's
timing record when the handler returns. The loop runs in the worker's own thread, so a thread-local is exact here."""

from __future__ import annotations

import threading
from typing import Any

_notes = threading.local()


def note(**values: Any) -> None:
    current = getattr(_notes, "values", None) or {}
    current.update(values)
    _notes.values = current


def add(name: str, amount: int = 1) -> None:
    current = getattr(_notes, "values", None) or {}
    current[name] = int(current.get(name, 0)) + amount
    _notes.values = current


def take() -> dict[str, Any]:
    values = getattr(_notes, "values", None) or {}
    _notes.values = {}
    return values
