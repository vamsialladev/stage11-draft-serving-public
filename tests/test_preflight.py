"""Preflight says set / missing / invalid, and never prints a value."""

from __future__ import annotations

from pathlib import Path

from s11 import preflight

FAKE_KEY = "sk-ant-" + "x" * 60  # a fake shape, not a key


def _good() -> dict[str, str]:
    return {
        "ANTHROPIC_API_KEY": FAKE_KEY,
        "ANTHROPIC_MODEL": "claude-haiku-5-5",
        "AI_PROVIDER": "anthropic",
        "FEATURE_LIVE_AI": "true",
        "LLM_BUDGET_USD_PER_RUN": "0.50",
        "LLM_BUDGET_USD_DAILY": "3",
        "LLM_BUDGET_USD_TOTAL": "3",
    }


def test_ready_and_no_value_printed() -> None:
    lines, ready = preflight.check("api-live", _good())
    assert ready
    text = "\n".join(lines)
    assert FAKE_KEY not in text and "x" * 20 not in text
    assert all(line.endswith(": set") for line in lines)


def test_missing_and_invalid_are_named_without_values() -> None:
    values = _good() | {"ANTHROPIC_API_KEY": "not-a-key-value-123", "LLM_BUDGET_USD_PER_RUN": "25"}
    del values["FEATURE_LIVE_AI"]
    lines, ready = preflight.check("api-live", values)
    assert not ready
    assert "ANTHROPIC_API_KEY: invalid (expected an Anthropic API key)" in lines
    assert any(line.startswith("FEATURE_LIVE_AI: missing") for line in lines)
    assert any(line.startswith("LLM_BUDGET_USD_PER_RUN: invalid") for line in lines)
    assert "not-a-key-value-123" not in "\n".join(lines)


def test_a_model_outside_stage9s_list_is_refused() -> None:
    lines, ready = preflight.check("api-live", _good() | {"ANTHROPIC_MODEL": "some-other-model"})
    assert not ready
    assert any(line.startswith("ANTHROPIC_MODEL: invalid") for line in lines)


def test_process_environment_wins_over_the_file(tmp_path: Path) -> None:
    env_file = tmp_path / ".env"
    env_file.write_text("AI_PROVIDER=mock\nFEATURE_LIVE_AI=false\n", encoding="utf-8")
    merged = preflight.merged({"AI_PROVIDER": "anthropic"}, env_file)
    assert merged["AI_PROVIDER"] == "anthropic"
    assert merged["FEATURE_LIVE_AI"] == "false"


def test_env_is_git_ignored_here() -> None:
    assert preflight.env_file_problems() == []


def test_gpu_runpod_profile_names_without_values() -> None:
    fake_runpod, fake_vllm = "rp" + "z" * 40, "v" * 48  # fake shapes, not keys
    good = {"RUNPOD_API_KEY": fake_runpod, "S11_VLLM_API_KEY": fake_vllm, "S11_GPU_CAP_USD": "25"}
    lines, ready = preflight.check("gpu-runpod", good)
    assert ready and all(line.endswith(": set") for line in lines)
    assert fake_runpod not in "\n".join(lines) and fake_vllm not in "\n".join(lines)
    lines, ready = preflight.check("gpu-runpod", good | {"S11_GPU_CAP_USD": "40", "S11_VLLM_API_KEY": "short"})
    assert not ready
    assert any(line.startswith("S11_GPU_CAP_USD: invalid") for line in lines)  # above the owner's $25 cap
    assert any(line.startswith("S11_VLLM_API_KEY: invalid") for line in lines)
    lines, ready = preflight.check("gpu-runpod", {})
    assert not ready and sum(line.endswith(")") and ": missing" in line for line in lines) == 3


def test_env_example_lists_names_only() -> None:
    example = (preflight.ROOT / ".env.example").read_text(encoding="utf-8")
    for line in example.splitlines():
        if line and not line.startswith("#"):
            name, _, value = line.partition("=")
            assert name in {v.name for v in preflight.PROFILES["api-live"]}
            assert not value.startswith("sk-ant-")
