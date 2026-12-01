"""The AI runtime every arm runs with: Stage 9's app path, circuit breaker on (D-005).

    shared per run:   GuardedModel(<model>, breaker_for(...))     <- exactly what runtime_from_settings builds
    per worker:       SpendGuard( TimedProvider( shared ) )       <- Stage 11's outer wrappers only

Live: `app.services.assisted.runtime_from_settings` builds the provider and caps from the same settings the app reads.
If it says live AI isn't set up, the run is refused (no silent fallback to mock). Mock: the same breaker wrapping around
Stage 9's `RulesMockModel`, so the code path is the same and a mock run proves the pipeline, never quality.
`SimulatedDelay` adds seeded sleeps to a mock, for driver tests only; its results are labelled SIMULATED.
"""

from __future__ import annotations

import os
import random
import threading
import time
from dataclasses import dataclass
from typing import Any

from s11.paths import use_stage9
from s11.spend import Budget, SpendGuard
from s11.timing import Recorder, TimedProvider

use_stage9()

from app.adapters.circuit import GuardedModel, breaker_for  # noqa: E402
from app.adapters.mock_model import RulesMockModel  # noqa: E402
from app.ai.config import ai_config  # noqa: E402
from app.ai.harness import AiRuntime, SpendCaps  # noqa: E402
from app.services.assisted import runtime_from_settings  # noqa: E402
from app.settings import AppSettings  # noqa: E402

CUSTOMER = "hg-demo"
MOCK, LIVE = "mock", "live"


class RunRefused(Exception):
    pass


class SimulatedDelay:
    """Mock only: sleeps a seeded, log-normal time per call before answering. For queueing tests, never for results."""

    def __init__(self, inner: Any, median_s: float, sigma: float = 0.35, seed: int = 11) -> None:
        if not inner.is_mock:
            raise ValueError("SimulatedDelay wraps mock providers only")
        self.inner, self.median_s, self.sigma = inner, median_s, sigma
        self.name, self.model_id, self.is_mock = inner.name, f"{inner.model_id}+simulated-delay", True
        self._rng = random.Random(seed)
        self._lock = threading.Lock()

    def _sleep(self) -> None:
        with self._lock:
            seconds = self.median_s * self._rng.lognormvariate(0.0, self.sigma)
        time.sleep(seconds)

    def complete(self, *args: Any, **kwargs: Any) -> Any:
        self._sleep()
        return self.inner.complete(*args, **kwargs)

    def read_image(self, *args: Any, **kwargs: Any) -> Any:
        self._sleep()
        return self.inner.read_image(*args, **kwargs)


def settings_for(kind: str) -> AppSettings:
    """The AI fields of Stage 9's AppSettings, from the environment (live) or fixed (mock). The database URL is unused:
    each world brings its own."""
    if kind == MOCK:
        return AppSettings(database_url="sqlite:///unused", ai_provider="mock")
    return AppSettings(
        database_url="sqlite:///unused",
        ai_provider=os.environ.get("AI_PROVIDER", "").strip(),
        feature_live_ai=os.environ.get("FEATURE_LIVE_AI", "").strip().lower() == "true",
        anthropic_model=os.environ.get("ANTHROPIC_MODEL", "").strip(),
        ai_budget_per_run_usd=float(os.environ.get("LLM_BUDGET_USD_PER_RUN", "1.0")),
        ai_budget_daily_usd=float(os.environ.get("LLM_BUDGET_USD_DAILY", "5.0")),
        ai_budget_total_usd=float(os.environ.get("LLM_BUDGET_USD_TOTAL", "5.0")),
    )


@dataclass
class SharedRuntime:
    kind: str
    provider: Any  # GuardedModel(...)
    caps: SpendCaps
    price: Any  # Stage 9 ModelPrice, None for mock
    budget: Budget | None
    max_output_tokens: int
    label: str

    def for_worker(self, recorder: Recorder) -> AiRuntime:
        timed = TimedProvider(self.provider, recorder)
        if self.budget is None:
            return AiRuntime(timed, self.caps)
        return AiRuntime(SpendGuard(timed, self.price, self.budget, self.max_output_tokens), self.caps)


def build(
    kind: str,
    run_id: str,
    run_limit_usd: float = 0.0,
    simulated_delay_s: float | None = None,
    *,
    budget: Budget | None = None,
    delay_seed: int = 11,
    arm: str = "a",
) -> SharedRuntime:
    """`budget`: a worker process passes the run's shared budget (built once, in the parent). Each process builds its
    own provider and breaker, as each Stage 9 worker process does. `arm`: "a" (the API as is) or "b" (templates and
    an exact cache in front of the same API provider, `arms/b_rules`)."""
    limits = ai_config(CUSTOMER).limits
    if kind == MOCK:
        settings = settings_for(MOCK)
        inner: Any = RulesMockModel()
        if simulated_delay_s:
            inner = SimulatedDelay(inner, simulated_delay_s, seed=delay_seed)
        caps = SpendCaps(settings.ai_budget_per_run_usd, settings.ai_budget_daily_usd, settings.ai_budget_total_usd)
        provider = GuardedModel(inner, breaker_for("model:mock"))  # the same wrapping runtime_from_settings gives live
        label = "MOCK " + inner.model_id + (" (SIMULATED delay)" if simulated_delay_s else "")
        provider, label = _arm(arm, provider, label)
        return SharedRuntime(MOCK, provider, caps, None, None, limits.max_output_tokens, label)
    if kind != LIVE:
        raise RunRefused(f"unknown runtime kind {kind!r}")
    if simulated_delay_s:
        raise RunRefused("a simulated delay is for mock runs only")
    if run_limit_usd <= 0:
        raise RunRefused("a live run needs a run limit approved by the owner")
    if arm == "c":
        return _selfhost(limits.max_output_tokens)
    runtime = runtime_from_settings(settings_for(LIVE))
    if runtime.provider is None or runtime.provider.is_mock:
        raise RunRefused(f"live AI isn't set up: {runtime.unavailable_reason or 'the settings give a mock'}")
    price = ai_config(CUSTOMER).models.get(runtime.provider.model_id)
    if price is None or price.deprecated:
        raise RunRefused(f"{runtime.provider.model_id} isn't on Stage 9's allowed list")
    budget = budget or Budget(run_id, run_limit_usd)
    provider, label = _arm(arm, runtime.provider, f"LIVE {runtime.provider.model_id}")
    return SharedRuntime(LIVE, provider, runtime.caps, price, budget, limits.max_output_tokens, label)


SELFHOST_CHECKED_ON = "self-hosted: $0 per token; GPU time is costed in Stage 11's ledger (D-008)"


def add_selfhost_price(model_id: str) -> None:
    """D-008: Stage 9 runs only models on its price list (ENT-15). The self-hosted model goes on the cached list in
    memory, at $0 per token, for this process only; Stage 9's files are unchanged. Never replaces a listed model."""
    from app.ai.config import ModelPrice

    models = ai_config(CUSTOMER).models
    if model_id in models and models[model_id].checked_on != SELFHOST_CHECKED_ON:
        raise RunRefused(f"{model_id} is already on Stage 9's list with a real price: not a self-hosted model")
    models[model_id] = ModelPrice(0.0, 0.0, SELFHOST_CHECKED_ON)


def selfhost_config(number: str) -> dict[str, Any]:
    import yaml

    from s11.paths import ROOT

    configs = yaml.safe_load((ROOT / "arms" / "c_selfhost" / "configs.yaml").read_text(encoding="utf-8"))["configs"]
    if number not in configs:
        raise RunRefused(f"arm C config {number!r} isn't in arms/c_selfhost/configs.yaml ({sorted(configs)})")
    return configs[number]


def server_root(url: str) -> str:
    """The server's root URL: the adapter adds `/v1/chat/completions` itself, so a trailing `/v1` is dropped (the
    M6 dry run found the two conventions mixed: every call was a 404)."""
    url = url.strip().rstrip("/")
    return url[: -len("/v1")] if url.endswith("/v1") else url


def _selfhost(max_output_tokens: int) -> SharedRuntime:
    """Arm C: Stage 9's loop over an OpenAI-compatible server (vLLM on the GPU pod), the same breaker wrapping as live.
    Settings from the environment: S11_ARMC_BASE_URL, S11_ARMC_MODEL, S11_ARMC_CONFIG, S11_VLLM_API_KEY. No API
    spend is possible, so there is no API budget; GPU seconds go in the ledger per session."""
    from arms.c_selfhost.openai_compat import OpenAICompatibleModel

    base_url = server_root(os.environ.get("S11_ARMC_BASE_URL", ""))
    model_id = os.environ.get("S11_ARMC_MODEL", "").strip()
    number = os.environ.get("S11_ARMC_CONFIG", "").strip()
    key = os.environ.get("S11_VLLM_API_KEY", "").strip()
    if not (base_url and model_id and number and key):
        raise RunRefused("arm C isn't set up: S11_ARMC_BASE_URL, S11_ARMC_MODEL, S11_ARMC_CONFIG and S11_VLLM_API_KEY")
    if not (base_url.startswith("https://") or base_url.startswith("http://127.0.0.1")):
        raise RunRefused("arm C's server must be https (or 127.0.0.1 for local tests): the key travels with every call")
    config = selfhost_config(number)
    add_selfhost_price(model_id)
    inner = OpenAICompatibleModel(base_url, model_id, api_key=key, extra_body=config.get("extra_body") or {})
    settings = settings_for(LIVE)
    caps = SpendCaps(settings.ai_budget_per_run_usd, settings.ai_budget_daily_usd, settings.ai_budget_total_usd)
    provider = GuardedModel(inner, breaker_for(f"model:{model_id}"))
    label = f"LIVE ARM C config {number}: {model_id} (self-hosted, OpenAI-compatible)"
    return SharedRuntime(LIVE, provider, caps, ai_config(CUSTOMER).models[model_id], None, max_output_tokens, label)


def _arm(arm: str, provider: Any, label: str) -> tuple[Any, str]:
    if arm == "a":
        return provider, label
    if arm == "b":
        from arms.b_rules.provider import ArmBProvider

        return ArmBProvider(provider), f"ARM B (templates + exact cache) over {label}"
    raise RunRefused(f"unknown arm {arm!r}")
