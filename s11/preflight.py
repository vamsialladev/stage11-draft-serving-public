"""Is this machine ready for a profile? Prints set / missing / invalid per setting, never a value (Stage 9 pattern).

    vendor/stage9/.venv/Scripts/python.exe -m s11.preflight --profile api-live

Reads the process environment, then `.env` in this folder (the process wins), without changing either. Exit 0 = ready.
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path

from dotenv import dotenv_values

from s11.paths import ROOT

ENV_FILE = ROOT / ".env"
ALLOWED_MODELS = ("claude-haiku-5-5",)  # Stage 9's config/ai/hg-demo.yaml allowed list at the pin
MAX_PER_RUN_USD = 1.0


@dataclass(frozen=True)
class Var:
    name: str
    ok: Callable[[str], bool]
    expect: str


def _number_at_most(limit: float) -> Callable[[str], bool]:
    def check(value: str) -> bool:
        try:
            return 0 < float(value) <= limit
        except ValueError:
            return False

    return check


PROFILES: dict[str, tuple[Var, ...]] = {
    "mock": (),
    "api-live": (
        Var("ANTHROPIC_API_KEY", lambda v: v.startswith("sk-ant-") and len(v) >= 40, "an Anthropic API key"),
        Var("ANTHROPIC_MODEL", lambda v: v in ALLOWED_MODELS, "one of " + ", ".join(ALLOWED_MODELS)),
        Var("AI_PROVIDER", lambda v: v == "anthropic", "anthropic"),
        Var("FEATURE_LIVE_AI", lambda v: v.lower() == "true", "true"),
        Var("LLM_BUDGET_USD_PER_RUN", _number_at_most(MAX_PER_RUN_USD), f"a number above 0, at most {MAX_PER_RUN_USD}"),
        Var("LLM_BUDGET_USD_DAILY", _number_at_most(10.0), "a number above 0, at most 10"),
        Var("LLM_BUDGET_USD_TOTAL", _number_at_most(10.0), "a number above 0, at most 10"),
    ),
    # M6 (RunPod, owner-approved cap $25, only after M2): set with scripts/set_env_secret.ps1, never pasted in chat
    "gpu-runpod": (
        Var("RUNPOD_API_KEY", lambda v: len(v) >= 20 and " " not in v, "a RunPod API key (Settings, API Keys)"),
        Var(
            "S11_VLLM_API_KEY",
            lambda v: len(v) >= 32 and " " not in v,
            "a random key of 32+ characters (set_env_secret.ps1 -Generate)",
        ),
        Var("S11_GPU_CAP_USD", _number_at_most(25.0), "a number above 0, at most 25 (the owner's M6 cap)"),
    ),
    # an arm C run (M6): the pod's server, set per session; no Anthropic key needed
    "armc-live": (
        Var(
            "S11_ARMC_BASE_URL",
            lambda v: v.startswith("https://") or v.startswith("http://127.0.0.1"),
            "the vLLM server's root URL (a trailing /v1 is dropped): https, or http://127.0.0.1 for local tests",
        ),
        Var("S11_ARMC_MODEL", lambda v: bool(v) and " " not in v, "the served model name, e.g. Qwen/Qwen3-8B"),
        Var("S11_ARMC_CONFIG", lambda v: v in ("1", "2"), "1 or 2 (arms/c_selfhost/configs.yaml)"),
        Var(
            "S11_VLLM_API_KEY",
            lambda v: len(v) >= 32 and " " not in v,
            "a random key of 32+ characters (set_env_secret.ps1 -Generate)",
        ),
    ),
}


def merged(environ: Mapping[str, str], env_file: Path = ENV_FILE) -> dict[str, str]:
    values = {k: v for k, v in dotenv_values(env_file).items() if v is not None} if env_file.exists() else {}
    values.update({k: v for k, v in environ.items()})
    return values


def env_file_problems(env_file: Path = ENV_FILE) -> list[str]:
    problems = []
    tracked = subprocess.run(
        ["git", "-C", str(ROOT), "ls-files", "--error-unmatch", env_file.name], capture_output=True, check=False
    )
    if tracked.returncode == 0:
        problems.append(".env is tracked by git: remove it from the index before anything else")
    ignored = subprocess.run(
        ["git", "-C", str(ROOT), "check-ignore", "-q", env_file.name], capture_output=True, check=False
    )
    if ignored.returncode != 0:
        problems.append(".env is not git-ignored")
    return problems


def check(profile: str, values: Mapping[str, str]) -> tuple[list[str], bool]:
    lines, ready = [], True
    for var in PROFILES[profile]:
        raw = (values.get(var.name) or "").strip()
        if not raw:
            lines.append(f"{var.name}: missing (expected {var.expect})")
            ready = False
        elif not var.ok(raw):
            lines.append(f"{var.name}: invalid (expected {var.expect})")
            ready = False
        else:
            lines.append(f"{var.name}: set")
    return lines, ready


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--profile", required=True, choices=sorted(PROFILES))
    args = parser.parse_args(argv)
    lines, ready = check(args.profile, merged(os.environ))
    for problem in env_file_problems():
        lines.append(problem)
        ready = False
    print(f"profile {args.profile}: {'READY' if ready else 'NOT READY'}")
    for line in lines:
        print(f"  {line}")
    return 0 if ready else 1


if __name__ == "__main__":
    sys.exit(main())
