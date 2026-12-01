"""Gateway settings, from the environment. Keys are stored as SHA-256 hashes only; a key is shown once, when made."""

from __future__ import annotations

import hashlib
import hmac
import os
from dataclasses import dataclass, field


def key_hash(key: str) -> str:
    return hashlib.sha256(key.encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class Caller:
    name: str
    hash: str
    rate_per_s: float
    burst: int


@dataclass(frozen=True)
class Backend:
    name: str
    base_url: str  # OpenAI-compatible, e.g. http://127.0.0.1:8081 (llama-server) or the vLLM server
    model: str
    timeout_s: float = 60.0
    api_key_env: str = ""  # name of an env var holding the backend's own key, if it needs one


@dataclass(frozen=True)
class GatewayConfig:
    callers: tuple[Caller, ...]
    primary: Backend
    fallback: Backend | None = None
    max_in_flight: int = 2  # what the backend can run at once (llama-server --parallel, vLLM max sequences)
    max_queue: int = 8  # waiting requests beyond that; more get 503
    default_deadline_s: float = 30.0
    max_deadline_s: float = 120.0
    retry_after_floor_s: int = 1
    retry_after_cap_s: int = 30
    circuit_failures: int = 5
    circuit_cooldown_s: float = 30.0
    log_path: str = ""  # JSON lines, one per request; never content
    extra: dict[str, str] = field(default_factory=dict)

    def caller_for(self, presented: str | None) -> Caller | None:
        if not presented:
            return None
        digest = key_hash(presented)
        for caller in self.callers:
            if hmac.compare_digest(caller.hash, digest):
                return caller
        return None


def callers_from_env(raw: str, rate_per_s: float, burst: int) -> tuple[Caller, ...]:
    """`S11_GATEWAY_KEYS="agent-console:<sha256>,load-test:<sha256>"`."""
    out = []
    for entry in (e.strip() for e in raw.split(",") if e.strip()):
        name, _, digest = entry.partition(":")
        if len(digest) != 64 or not all(c in "0123456789abcdef" for c in digest):
            raise ValueError(f"S11_GATEWAY_KEYS entry for {name!r} isn't name:<64 hex sha256>")
        out.append(Caller(name, digest, rate_per_s, burst))
    return tuple(out)


def from_env() -> GatewayConfig:
    env = os.environ
    primary = Backend(
        "primary",
        env.get("S11_BACKEND_URL", "http://127.0.0.1:8081"),
        env.get("S11_BACKEND_MODEL", "local"),
        float(env.get("S11_BACKEND_TIMEOUT_S", "60")),
        env.get("S11_BACKEND_KEY_ENV", ""),
    )
    fallback = None
    if env.get("S11_FALLBACK_URL"):
        fallback = Backend(
            "fallback",
            env["S11_FALLBACK_URL"],
            env.get("S11_FALLBACK_MODEL", "fallback"),
            float(env.get("S11_FALLBACK_TIMEOUT_S", "60")),
            env.get("S11_FALLBACK_KEY_ENV", ""),
        )
    return GatewayConfig(
        callers=callers_from_env(
            env.get("S11_GATEWAY_KEYS", ""),
            float(env.get("S11_RATE_PER_S", "2")),
            int(env.get("S11_RATE_BURST", "4")),
        ),
        primary=primary,
        fallback=fallback,
        max_in_flight=int(env.get("S11_MAX_IN_FLIGHT", "2")),
        max_queue=int(env.get("S11_MAX_QUEUE", "8")),
        default_deadline_s=float(env.get("S11_DEFAULT_DEADLINE_S", "30")),
        log_path=env.get("S11_GATEWAY_LOG", ""),
    )
