"""Arm C's runtime: the self-hosted model through Stage 9's app path, on its price list at $0 (D-008), never a
silent fallback, never a plain-http key outside 127.0.0.1."""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from app.adapters.circuit import GuardedModel
from app.ai.config import ai_config
from app.ai.harness import _price

from arms.c_selfhost.openai_compat import OpenAICompatibleModel
from s11 import preflight, runtime

MODEL = "test-org/selfhost-model"
FAKE_KEY = "v" * 48  # a fake shape, not a key
ENV = {
    "S11_ARMC_BASE_URL": "http://127.0.0.1:9/v1",
    "S11_ARMC_MODEL": MODEL,
    "S11_ARMC_CONFIG": "2",
    "S11_VLLM_API_KEY": FAKE_KEY,
}


@pytest.fixture
def armc_env(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    for name, value in ENV.items():
        monkeypatch.setenv(name, value)
    yield
    ai_config(runtime.CUSTOMER).models.pop(MODEL, None)  # the in-memory entry is per process: leave none behind


def test_builds_stage9s_wrapping_at_zero_price(armc_env: None) -> None:
    shared = runtime.build(runtime.LIVE, "t", 1.0, arm="c")
    assert isinstance(shared.provider, GuardedModel)
    inner = shared.provider.inner
    assert isinstance(inner, OpenAICompatibleModel) and inner.model_id == MODEL and not inner.is_mock
    assert inner.extra_body == {"chat_template_kwargs": {"enable_thinking": False}}  # config 2
    assert shared.budget is None  # no API spend is possible
    assert "ARM C config 2" in shared.label and FAKE_KEY not in shared.label
    price = _price(ai_config(runtime.CUSTOMER), shared.provider)  # Stage 9's own check now lets it run
    assert price is not None and price.cost_microusd(10_000, 2_000) == 0


def test_a_trailing_v1_is_dropped(armc_env: None, monkeypatch: pytest.MonkeyPatch) -> None:
    # the M6 dry run: the adapter adds /v1/chat/completions, so a base ending in /v1 gave a 404 on every call
    assert runtime.server_root("https://pod-8000.proxy.runpod.net/v1/") == "https://pod-8000.proxy.runpod.net"
    assert runtime.server_root("http://127.0.0.1:18181") == "http://127.0.0.1:18181"
    shared = runtime.build(runtime.LIVE, "t", 1.0, arm="c")
    assert shared.provider.inner.base_url == "http://127.0.0.1:9"


def test_refuses_without_settings(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in ENV:
        monkeypatch.delenv(name, raising=False)
    with pytest.raises(runtime.RunRefused, match="arm C isn't set up"):
        runtime.build(runtime.LIVE, "t", 1.0, arm="c")


def test_refuses_plain_http_off_this_machine(armc_env: None, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("S11_ARMC_BASE_URL", "http://203.0.113.7:8000/v1")
    with pytest.raises(runtime.RunRefused, match="must be https"):
        runtime.build(runtime.LIVE, "t", 1.0, arm="c")


def test_never_reprices_a_listed_model() -> None:
    with pytest.raises(runtime.RunRefused, match="real price"):
        runtime.add_selfhost_price("claude-haiku-5-5")
    assert ai_config(runtime.CUSTOMER).models["claude-haiku-5-5"].output_per_mtok > 0


def test_configs() -> None:
    assert runtime.selfhost_config("1")["extra_body"] == {}
    assert "--tool-call-parser hermes" in runtime.selfhost_config("1")["server_flags"]
    with pytest.raises(runtime.RunRefused, match="isn't in"):
        runtime.selfhost_config("3")


def test_context_fits_an_l4_and_matches_across_configs() -> None:
    # D-018: 32768 needed 4.5 GiB of KV cache, the L4 had 3.58 GiB after the weights (m6-diag-1)
    import re

    lengths = {n: re.search(r"--max-model-len (\d+)", runtime.selfhost_config(n)["server_flags"]) for n in "12"}
    assert {int(m.group(1)) for m in lengths.values() if m} == {16384}


def test_armc_preflight_names_without_values() -> None:
    lines, ready = preflight.check("armc-live", ENV | {"S11_ARMC_BASE_URL": "https://pod-8000.proxy.example/v1"})
    assert ready and FAKE_KEY not in "\n".join(lines)
    lines, ready = preflight.check("armc-live", ENV | {"S11_ARMC_BASE_URL": "http://203.0.113.7/v1"})
    assert not ready and any(line.startswith("S11_ARMC_BASE_URL: invalid") for line in lines)
