"""D-017's self-diagnosing pod: no secret in the command, only the token reads the files, logs saved redacted."""

from __future__ import annotations

import base64
import importlib.util
import json
import os
import shutil
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
SPEC = importlib.util.spec_from_file_location("m6_diag", SCRIPTS / "m6_diag.py")
assert SPEC and SPEC.loader
diag = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(diag)

MODEL, REV = "Qwen/Qwen3-8B", "b968826d9c46dd6066d109eabc6255188de91218"
FLAGS = "--enable-auto-tool-choice --tool-call-parser hermes --max-model-len 32768"
TOKEN = "t" * 40


def test_docker_args_replace_the_entrypoint_and_carry_no_secret() -> None:
    parsed = json.loads(diag.docker_args())
    assert parsed["entrypoint"] == ["/bin/bash", "-c"]
    assert parsed["cmd"] == [diag.BOOTSTRAP]
    assert TOKEN not in diag.docker_args()


def test_vllm_keeps_config_flags_and_stays_local() -> None:
    args = diag.vllm_args(MODEL, REV, FLAGS)
    assert args.startswith(f"{MODEL} --revision {REV} ")
    assert "--host 127.0.0.1 --port 8001" in args
    assert args.endswith(FLAGS)
    assert "--api-key" not in args


def test_env_round_trips_and_only_the_token_is_secret() -> None:
    env = diag.pod_env(MODEL, REV, FLAGS, TOKEN)
    assert set(env) == {"S11_DIAG_SH", "S11_DIAG_SRV", "S11_DIAG_TOKEN"}
    sh = base64.b64decode(env["S11_DIAG_SH"]).decode()
    assert f"vllm serve {diag.vllm_args(MODEL, REV, FLAGS)} > $D/vllm.log 2>&1" in sh
    assert "VLLM_EXIT" in sh and "memory.events" in sh
    assert TOKEN not in sh
    compile(base64.b64decode(env["S11_DIAG_SRV"]).decode(), "server", "exec")


@pytest.mark.skipif(sys.platform == "win32" or shutil.which("bash") is None, reason="needs a Linux bash (CI)")
def test_script_is_valid_bash() -> None:
    script = diag.script(MODEL, REV, FLAGS)
    done = subprocess.run(["bash", "-n"], check=False, input=script, text=True, capture_output=True)
    assert done.returncode == 0, done.stderr


def test_smoke_snippet_is_valid_python() -> None:
    compile(diag.SMOKE.replace("MODEL", MODEL).replace("PORT", "8001"), "smoke", "exec")


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def test_server_answers_only_the_token_and_only_its_files(tmp_path: Path) -> None:
    (tmp_path / "vllm.log").write_bytes(b"hello log\n")
    (tmp_path / "secret.txt").write_text("nope", encoding="utf-8")
    port = _free_port()
    env = os.environ | {"S11_DIAG_TOKEN": TOKEN, "S11_DIAG_DIR": str(tmp_path), "S11_DIAG_PORT": str(port)}
    proc = subprocess.Popen([sys.executable, "-I", "-c", diag.SERVER], env=env)
    try:

        def get(path: str, token: str | None) -> tuple[int, str]:
            req = urllib.request.Request(f"http://127.0.0.1:{port}{path}")
            if token:
                req.add_header("Authorization", f"Bearer {token}")
            try:
                with urllib.request.urlopen(req, timeout=5) as r:  # noqa: S310 (a local http:// URL)
                    return r.status, r.read().decode()
            except urllib.error.HTTPError as e:
                return e.code, ""

        for _ in range(50):
            try:
                socket.create_connection(("127.0.0.1", port), timeout=0.2).close()
                break
            except OSError:
                time.sleep(0.1)
        assert get("/vllm.log", TOKEN) == (200, "hello log\n")
        assert get("/vllm.log", None)[0] == 401
        assert get("/vllm.log", "wrong")[0] == 401
        assert get("/secret.txt", TOKEN)[0] == 404
        assert get("/../secret.txt", TOKEN)[0] == 404
        assert get("/smoke.txt", TOKEN) == (200, "")
    finally:
        proc.kill()
        proc.wait()


def test_redact_masks_given_secrets_and_known_shapes() -> None:
    text = (
        f"key {TOKEN} rpa_ABCDEFGH12345678 hf_abcdefgh123 sk-ant-xxxxxxxxxxxx "
        "api_key='abc123' token: zzz password=hunter2 normal words"
    )
    out = diag.redact(text, [TOKEN])
    for leaked in (TOKEN, "rpa_ABCDEFGH", "hf_abcdefgh", "sk-ant-x", "abc123", "zzz", "hunter2"):
        assert leaked not in out
    assert "api_key='[masked]" in out and "normal words" in out


def test_phase_and_error_lines() -> None:
    assert diag.phase("boot 1; phase exited 1; 2026-11-29T00:00:00Z") == "exited"
    assert diag.phase("boot 2; phase served; x") == "served"
    assert diag.phase("") == ""
    log = "INFO fine\nValueError: max seq len 32768 too large\nVLLM_EXIT 1 now\n"
    assert diag.error_lines(log) == ["ValueError: max seq len 32768 too large", "VLLM_EXIT 1 now"]
