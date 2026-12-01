"""M6's pod script: the cap holds, the pod is Secure Cloud, keys never reach the command line or a stored record."""

from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

SPEC = importlib.util.spec_from_file_location("m6_pod", Path(__file__).resolve().parents[1] / "scripts" / "m6_pod.py")
assert SPEC and SPEC.loader
m6 = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(m6)


def test_cap_holds() -> None:
    assert m6.check_cap(0.0, 0.69, 5.0, 25.0) == pytest.approx(3.45)
    with pytest.raises(m6.Refused, match="> cap"):
        m6.check_cap(22.0, 0.69, 5.0, 25.0)
    with pytest.raises(m6.Refused, match="owner's \\$25"):
        m6.check_cap(0.0, 0.69, 1.0, 40.0)
    with pytest.raises(m6.Refused, match="positive"):
        m6.check_cap(0.0, 0.0, 1.0, 25.0)


def test_only_gpu_rows_count() -> None:
    rows = [{"kind": "api", "cost_usd": 1.0}, {"kind": "gpu", "cost_usd": 0.5}, {"kind": "gpu", "cost_usd": 0.25}]
    assert m6.gpu_spent(rows) == 0.75


def test_session_cost_rounds_up() -> None:
    cost = m6.session_cost(0.69, "2026-11-28T10:00:00+00:00", "2026-11-28T11:30:01+00:00")
    assert cost >= 0.69 * 1.5 and cost - 0.69 * 1.5 < 0.001


def test_create_is_secure_and_carries_no_key() -> None:
    cmd = m6.create_command("1", "--enable-auto-tool-choice --tool-call-parser hermes", "m6-c1-s1")
    assert cmd[cmd.index("--cloud-type") + 1] == "SECURE"
    assert cmd[cmd.index("--image") + 1].startswith("vllm/vllm-openai@sha256:")
    assert "--env" not in cmd  # the key is added at call time, never logged with the command
    assert "--volume-in-gb" not in cmd and "--network-volume-id" not in cmd  # nothing left behind to bill
    args = cmd[cmd.index("--docker-args") + 1]
    assert f"--revision {m6.REVISION}" in args and "--tool-call-parser hermes" in args
    assert args.startswith(f"{m6.MODEL} ") and "--model" not in args  # `vllm serve <model>`: positional
    assert cmd[cmd.index("--min-cuda-version") + 1] == "13.0"  # the image is CUDA 13 (m6-c1-s1 crash-looped)


def test_crash_loop_is_seen_after_two_resets() -> None:
    assert not m6.crash_looping([5, 20, 35, 50, 65])  # loading
    assert not m6.crash_looping([42, 17, 32])  # one restart can be the first start's handover
    assert m6.crash_looping([42, 17, 32, 47, 8])


def test_safe_drops_the_environment() -> None:
    pod = {"id": "p1", "name": "s11-vllm-x", "env": {"VLLM_API_KEY": "secret"}, "cloudType": "SECURE"}
    assert m6.safe(pod) == {"id": "p1", "name": "s11-vllm-x", "cloudType": "SECURE"}


def test_price_comes_from_the_secure_listing() -> None:
    listing = [{"id": "NVIDIA L4", "securePrice": 0.71, "communityPrice": 0.43}, {"id": "NVIDIA A40"}]
    assert m6.find_price(listing) == 0.71
    # runpodctl v3.1.1's real shape (2026-11-29)
    real = [{"gpuId": "NVIDIA L4", "displayName": "L4", "secureCloud": True, "securePricePerHr": 0.69,
             "communityCloud": False, "communityPricePerHr": None}]  # fmt: skip
    assert m6.find_price(real) == 0.69
    with pytest.raises(m6.Refused, match="isn't offered on Secure Cloud"):
        m6.find_price([real[0] | {"secureCloud": False}])
    with pytest.raises(m6.Refused, match="no Secure Cloud price"):
        m6.find_price([{"id": "NVIDIA L4", "communityPrice": 0.43}])
    with pytest.raises(m6.Refused, match="isn't in"):
        m6.find_price({"gpus": [{"id": "NVIDIA A40", "securePrice": 0.4}]})


def test_proxy_url() -> None:
    assert m6.proxy_url("abc123") == "https://abc123-8000.proxy.runpod.net"  # the root: clients add /v1/...


@pytest.mark.parametrize("diag", [False, True])
def test_up_sends_the_right_command_and_stores_no_key(
    diag: bool, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import argparse
    import json

    key, runpod_key = "v" * 40, "r" * 30
    calls: list[list[str]] = []

    def fake_ctl(args: list[str], _values: dict[str, str]) -> object:
        calls.append(args)
        if args[1:3] == ["gpu", "list"]:
            return [{"gpuId": "NVIDIA L4", "secureCloud": True, "securePricePerHr": 0.69}]
        if args[1:3] == ["pod", "create"]:
            return {"id": "pod1", "name": "s11-vllm-t", "cloudType": "SECURE", "env": {"VLLM_API_KEY": key}}
        return []

    values = {"RUNPOD_API_KEY": runpod_key, "S11_VLLM_API_KEY": key, "S11_GPU_CAP_USD": "25"}
    monkeypatch.setattr(m6, "GPU_DIR", tmp_path)
    monkeypatch.setattr(m6, "_env", lambda: values)
    monkeypatch.setattr(m6, "_ctl", fake_ctl)
    monkeypatch.setattr(m6, "read_entries", lambda _p: [])
    monkeypatch.setattr(m6, "_watchdog", lambda _s: None)
    assert m6.cmd_up(argparse.Namespace(config="1", max_hours=0.3, session="t", diag=diag)) == 0
    create = next(c for c in calls if c[1:3] == ["pod", "create"])
    env = json.loads(create[create.index("--env") + 1])
    docker_args = create[create.index("--docker-args") + 1]
    if diag:
        assert set(env) == {"S11_DIAG_SH", "S11_DIAG_SRV", "S11_DIAG_TOKEN"}
        assert json.loads(docker_args)["entrypoint"] == ["/bin/bash", "-c"]
    else:
        assert env == {"VLLM_API_KEY": key}
        assert docker_args.startswith(f"{m6.MODEL} ")
    assert key not in docker_args
    stored = (tmp_path / "t.json").read_text(encoding="utf-8")
    assert key not in stored and runpod_key not in stored
    assert json.loads(stored)["mode"] == ("diag" if diag else "serve")


def test_experiment_cap_counts_only_its_own_sessions() -> None:
    rows = [{"kind": "gpu", "cost_usd": 0.6452, "run_id": "m6-c1-s3"},
            {"kind": "gpu", "cost_usd": 1.25, "run_id": "m6x-l40s-s1"},
            {"kind": "api", "cost_usd": 9.0, "run_id": "m6x-l40s-s1"}]  # fmt: skip
    assert m6.experiment_spent(rows, "m6x-") == 1.25
    m6.check_experiment_cap(1.25, 6.75, 8.0)  # exactly at the cap is allowed
    with pytest.raises(m6.Refused, match="its cap"):
        m6.check_experiment_cap(1.25, 6.76, 8.0)
    with pytest.raises(m6.Refused, match="positive"):
        m6.check_experiment_cap(0.0, 1.0, 0.0)


def test_only_the_recorded_gpus_can_be_asked_for() -> None:
    cmd = m6.create_command("2", "--max-model-len 16384", "m6x-l40s-s1", "NVIDIA L40S")
    assert cmd[cmd.index("--gpu-id") + 1] == "NVIDIA L40S"
    assert cmd[cmd.index("--cloud-type") + 1] == "SECURE"
    with pytest.raises(m6.Refused, match="decision record"):
        m6.create_command("2", "", "m6x-h100-s1", "NVIDIA H100 80GB HBM3")
    listing = [{"gpuId": "NVIDIA L4", "secureCloud": True, "securePricePerHr": 0.69},
               {"gpuId": "NVIDIA L40S", "secureCloud": True, "securePricePerHr": 1.09}]  # fmt: skip
    assert m6.find_price(listing, "NVIDIA L40S") == 1.09


def test_up_refuses_past_the_experiment_cap(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    import argparse

    def fake_ctl(args: list[str], _values: dict[str, str]) -> object:
        if args[1:3] == ["gpu", "list"]:
            return [{"gpuId": "NVIDIA L40S", "secureCloud": True, "securePricePerHr": 1.09}]
        if args[1:3] == ["pod", "create"]:
            raise AssertionError("no pod may be created past the cap")
        return []

    values = {"RUNPOD_API_KEY": "r" * 30, "S11_VLLM_API_KEY": "v" * 40, "S11_GPU_CAP_USD": "25"}
    monkeypatch.setattr(m6, "GPU_DIR", tmp_path)
    monkeypatch.setattr(m6, "_env", lambda: values)
    monkeypatch.setattr(m6, "_ctl", fake_ctl)
    monkeypatch.setattr(m6, "read_entries", lambda _p: [{"kind": "gpu", "cost_usd": 7.0, "run_id": "m6x-l40s-s1"}])
    base = {"config": "2", "diag": False, "gpu": "NVIDIA L40S", "exp_prefix": "m6x-", "exp_cap_usd": 8.0}
    with pytest.raises(m6.Refused, match="its cap"):
        m6.cmd_up(argparse.Namespace(**base, max_hours=1.0, session="m6x-l40s-s2"))
    with pytest.raises(m6.Refused, match="prefix"):
        m6.cmd_up(argparse.Namespace(**base, max_hours=0.1, session="m6-c2-s9"))
    assert not list(tmp_path.iterdir())  # refused before any record was written
