"""Make a gateway key: `python -m gateway.keys new agent-console`.

The key itself goes to a git-ignored file (`.gateway-keys/<name>.key`), shown nowhere else. The printed line is
the hash entry for `S11_GATEWAY_KEYS` in `.env`. The gateway only ever stores the hash.
"""

from __future__ import annotations

import secrets
import sys
from pathlib import Path

from gateway.config import key_hash

KEY_DIR = Path(__file__).resolve().parent.parent / ".gateway-keys"


def new(name: str, directory: Path = KEY_DIR) -> tuple[Path, str]:
    if not name.replace("-", "").isalnum():
        raise ValueError("a key name is letters, digits and dashes")
    directory.mkdir(exist_ok=True)
    path = directory / f"{name}.key"
    if path.exists():
        raise FileExistsError(f"{path} exists; delete it first to replace the key")
    key = "s11gw_" + secrets.token_urlsafe(32)
    path.write_text(key + "\n", encoding="utf-8")
    return path, f"{name}:{key_hash(key)}"


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] != "new":
        raise SystemExit("usage: python -m gateway.keys new <name>")
    where, entry = new(sys.argv[2])
    print(f"key written to {where} (git-ignored)")
    print(f"add to S11_GATEWAY_KEYS in .env: {entry}")
