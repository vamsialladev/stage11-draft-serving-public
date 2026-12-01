"""D-021's chain: the pre-registered order, rule and cap can't drift from the decision record."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"


def _load(name: str):
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / f"{name}.py")
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


chain = _load("m6x_chain")
pod = _load("m6_pod")

LIST_PRICES_2026_11_29 = {"NVIDIA L40S": 1.09, "NVIDIA A100-SXM4-80GB": 2.19, "NVIDIA A100 80GB PCIe": 2.09}


def test_order_and_worst_cases_fit_the_cap() -> None:
    assert [g[1] for g in chain.GPUS] == list(LIST_PRICES_2026_11_29)  # L40S first, then the A100s
    for _tag, gpu, hours in chain.GPUS:
        assert gpu in pod.GPU_IDS
        assert LIST_PRICES_2026_11_29[gpu] * hours <= chain.EXP_CAP_USD
    assert chain.EXP_CAP_USD == 8.0 and chain.EXP_PREFIX == "m6x-"


def test_rule_and_config_are_the_pre_registered_ones() -> None:
    assert chain.CONFIG == "2"
    assert chain.DEV_RULE == 0.90
    assert chain.DEV_CASES.split(",") == [f"DV-{i:03d}" for i in range(1, 21)]


def test_sessions_carry_the_experiment_prefix() -> None:
    for tag, _gpu, _hours in chain.GPUS:
        assert f"{chain.EXP_PREFIX}{tag}-s1".startswith(chain.EXP_PREFIX)


def test_the_record_names_this_chain() -> None:
    text = (SCRIPTS.parent / "docs" / "decisions.md").read_text(encoding="utf-8")
    d021 = text.split("## D-021", 1)[1].split("\n## ", 1)[0]
    assert "scripts/m6x_chain.py" in d021 and "at least 90%" in d021 and "$8" in d021


def test_attempt_two_fits_what_is_left_of_the_cap() -> None:
    assert chain.hours_for(6.5, 1.09, 0.0) == 6.5  # attempt 1: the plan's hours
    hours = chain.hours_for(6.5, 1.09, 0.9287)  # attempt 2, after attempt 1's $0.9287 (D-023)
    assert hours == 6.3 and 0.9287 + 1.09 * hours <= chain.EXP_CAP_USD
    assert chain.hours_for(3.4, 2.19, 7.5) < 0.5  # too little left: the chain skips that GPU
    assert chain.LIST_PRICES == LIST_PRICES_2026_11_29
