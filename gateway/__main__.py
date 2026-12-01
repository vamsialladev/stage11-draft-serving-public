"""`python -m gateway --port 8090`: the gateway on 127.0.0.1, settings from the environment (gateway/config.py)."""

from __future__ import annotations

import argparse

import uvicorn

from gateway.app import create_app
from gateway.config import from_env


def main() -> None:
    parser = argparse.ArgumentParser(prog="python -m gateway")
    parser.add_argument("--port", type=int, default=8090)
    args = parser.parse_args()
    config = from_env()
    if not config.callers:
        raise SystemExit("no callers: set S11_GATEWAY_KEYS (python -m gateway.keys new <name>)")
    uvicorn.run(create_app(config), host="127.0.0.1", port=args.port, log_level="warning")


if __name__ == "__main__":
    main()
