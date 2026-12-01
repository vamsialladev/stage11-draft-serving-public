"""Load profiles from `targets.yaml`, turned into arrival schedules (seeded, stored with each run)."""

from __future__ import annotations

import random
from dataclasses import dataclass

import yaml

from s11.paths import TARGETS


@dataclass(frozen=True)
class Schedule:
    profile: str
    mode: str  # open (Poisson arrivals) | closed (N workers, back to back)
    rate_per_hour: float | None
    duration_s: float | None
    repetition: int
    seed: int
    arrivals_s: tuple[float, ...]  # offsets from the start, open mode
    concurrency: int | None = None  # closed mode
    requests: int | None = None  # closed mode


def targets() -> dict:
    return yaml.safe_load(TARGETS.read_text(encoding="utf-8"))


def _value(node: object) -> float:
    return float(node["value"] if isinstance(node, dict) else node)  # type: ignore[index]


def poisson(rate_per_hour: float, duration_s: float, seed: int) -> tuple[float, ...]:
    rng, t, out = random.Random(seed), 0.0, []
    while True:
        t += rng.expovariate(rate_per_hour / 3600.0)
        if t >= duration_s:
            return tuple(out)
        out.append(round(t, 3))


def open_schedule(profile: str, repetition: int = 1) -> Schedule:
    p = targets()["load_profiles"][profile]
    rate = _value(p["rate_per_hour"] if "rate_per_hour" in p else p["busiest_hour_rate_per_hour"])
    duration = float(p.get("duration_minutes", 20)) * 60
    seed = 11_000 + 100 * list(targets()["load_profiles"]).index(profile) + repetition
    return Schedule(profile, "open", rate, duration, repetition, seed, poisson(rate, duration, seed))


def closed_schedule(concurrency: int, requests: int) -> Schedule:
    return Schedule("capacity_sweep", "closed", None, None, 1, 0, (), concurrency, requests)


def sweep_steps() -> list[int]:
    return [int(c) for c in targets()["load_profiles"]["capacity_sweep"]["concurrency_steps"]]
