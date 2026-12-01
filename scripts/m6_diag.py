"""A self-diagnosing vLLM pod for M6 (D-017): the container's own log, read without RunPod's log API.

The restricted RunPod key gets 403 from the pod-log endpoint on a real pod, though RunPod documents `pods:read`
(which the key has) as its scope. So a diagnostic pod replaces the image's entrypoint (`vllm serve`) with a bash
wrapper, through runpodctl's JSON `--docker-args` form (`{"entrypoint": [...], "cmd": [...]}`, read in runpodctl
v3.1.1's `ParseDockerArgs`):

1. writes host and container facts to `info.txt` (nvidia-smi, driver, torch's CUDA, memory limit, disk);
2. runs `vllm serve` with config 1's exact flags on 127.0.0.1:8001 (not exposed), stdout and stderr to `vllm.log`,
   and its exit code and the cgroup's OOM count when it stops;
3. once vLLM answers, asks it for one short reply (`smoke.txt`);
4. serves those files on port 8000 to requests that carry `Authorization: Bearer <S11_VLLM_API_KEY>` only (any
   other request gets 401). The wrapper stays up when vLLM dies, so the container doesn't restart and the log
   survives.

No key is given to vLLM (it isn't reachable from outside), the script and server travel base64-encoded in the
pod's environment, and everything fetched is redacted before it is saved.
"""

from __future__ import annotations

import base64
import json
import re

DIAG_DIR = "/s11diag"
VLLM_LOCAL_PORT = 8001
FILES = ("status", "info.txt", "vllm.log", "vllm.prev.log", "smoke.txt")

# Served on port 8000 inside the pod. Standard library only; the token is compared in constant time.
SERVER = r"""
import hmac, os, http.server, pathlib
TOKEN = ("Bearer " + os.environ["S11_DIAG_TOKEN"]).encode()
ROOT = pathlib.Path(os.environ.get("S11_DIAG_DIR", "/s11diag"))
FILES = {"/status", "/info.txt", "/vllm.log", "/vllm.prev.log", "/smoke.txt"}
class Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        if not hmac.compare_digest(self.headers.get("Authorization", "").encode(), TOKEN):
            self.send_response(401); self.end_headers(); return
        name = self.path.split("?")[0]
        if name not in FILES:
            self.send_response(404); self.end_headers(); return
        path = ROOT / name.lstrip("/")
        data = path.read_bytes()[-2_000_000:] if path.exists() else b""
        self.send_response(200)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)
    def log_message(self, *args):
        pass
port = int(os.environ.get("S11_DIAG_PORT", "8000"))
http.server.ThreadingHTTPServer(("0.0.0.0", port), Handler).serve_forever()
"""

SMOKE = r"""
import json, urllib.request
body = {"model": "MODEL", "messages": [{"role": "user", "content": "Reply with the word OK."}], "max_tokens": 16}
req = urllib.request.Request("http://127.0.0.1:PORT/v1/chat/completions", json.dumps(body).encode(),
                             {"Content-Type": "application/json"})
with urllib.request.urlopen(req, timeout=120) as r:
    out = json.load(r)
print(json.dumps({"finish_reason": out["choices"][0]["finish_reason"], "usage": out.get("usage"),
                  "content": out["choices"][0]["message"].get("content")}))
"""


def vllm_args(model: str, revision: str, server_flags: str) -> str:
    """Config 1's flags exactly, but on a local port: the diagnostic vLLM is never reachable from outside."""
    return (
        f"{model} --revision {revision} --served-model-name {model} "
        f"--host 127.0.0.1 --port {VLLM_LOCAL_PORT} {server_flags}"
    ).strip()


def script(model: str, revision: str, server_flags: str) -> str:
    smoke = SMOKE.replace("MODEL", model).replace("PORT", str(VLLM_LOCAL_PORT))
    smoke_b64 = base64.b64encode(smoke.encode()).decode()
    d = DIAG_DIR
    return f"""set -u
D=${{S11_DIAG_DIR:-{d}}}; export S11_DIAG_DIR=$D; mkdir -p $D
n=$(cat $D/boots 2>/dev/null || echo 0); n=$((n+1)); echo $n > $D/boots
[ -f $D/vllm.log ] && mv -f $D/vllm.log $D/vllm.prev.log
echo "boot $n; phase info; $(date -u +%FT%TZ)" > $D/status
{{
  echo "== boot $n $(date -u +%FT%TZ)"
  echo "== nvidia-smi"; nvidia-smi 2>&1
  echo "== driver"; cat /proc/driver/nvidia/version 2>&1
  echo "== torch"; python3 -c "import torch; print(torch.__version__, 'cuda', torch.version.cuda, \
'available', torch.cuda.is_available()); print(torch.cuda.get_device_name(0)); print('free,total', \
torch.cuda.mem_get_info())" 2>&1
  echo "== vllm"; python3 -c "import vllm; print(vllm.__version__)" 2>&1
  echo "== cuda env"; env | grep -E '^(NVIDIA|CUDA)_' | sed -E 's/=.*KEY.*/=[masked]/' 2>&1
  echo "== memory limit"; cat /sys/fs/cgroup/memory.max 2>&1; free -m 2>&1
  echo "== disk"; df -h / 2>&1
  echo "== cpus"; nproc 2>&1
}} > $D/info.txt 2>&1
(
  echo "boot $n; phase vllm; $(date -u +%FT%TZ)" > $D/status
  vllm serve {vllm_args(model, revision, server_flags)} > $D/vllm.log 2>&1
  code=$?
  echo "VLLM_EXIT $code $(date -u +%FT%TZ)" >> $D/vllm.log
  echo "== memory.events" >> $D/vllm.log; cat /sys/fs/cgroup/memory.events >> $D/vllm.log 2>&1
  echo "boot $n; phase exited $code; $(date -u +%FT%TZ)" > $D/status
) &
(
  for i in $(seq 1 120); do
    if python3 -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:{VLLM_LOCAL_PORT}/health', \
timeout=5)" 2>/dev/null; then
      echo "$(date -u +%FT%TZ)" > $D/smoke.txt
      echo {smoke_b64} | base64 -d | python3 - >> $D/smoke.txt 2>&1
      echo "SMOKE_EXIT $?" >> $D/smoke.txt
      echo "boot $n; phase served; $(date -u +%FT%TZ)" > $D/status
      break
    fi
    sleep 10
  done
) &
exec python3 -c "import base64, os; exec(base64.b64decode(os.environ['S11_DIAG_SRV']))"
"""


BOOTSTRAP = 'echo "$S11_DIAG_SH" | base64 -d > /tmp/s11diag.sh && exec bash /tmp/s11diag.sh'


def docker_args() -> str:
    """runpodctl's JSON form: replaces the image's `vllm serve` entrypoint with bash. No secret in it."""
    return json.dumps({"entrypoint": ["/bin/bash", "-c"], "cmd": [BOOTSTRAP]})


def pod_env(model: str, revision: str, server_flags: str, token: str) -> dict[str, str]:
    return {
        "S11_DIAG_SH": base64.b64encode(script(model, revision, server_flags).encode()).decode(),
        "S11_DIAG_SRV": base64.b64encode(SERVER.encode()).decode(),
        "S11_DIAG_TOKEN": token,
    }


_PATTERNS = (
    re.compile(r"rpa_[A-Za-z0-9]{8,}"),
    re.compile(r"hf_[A-Za-z0-9]{8,}"),
    re.compile(r"sk-[A-Za-z0-9_-]{10,}"),
    re.compile(r"(?i)\b(api[_-]?key|token|secret|password)(['\"]?\s*[:=]\s*['\"]?)[^\s,'\"}]+"),
)


def redact(text: str, secrets: list[str]) -> str:
    for s in secrets:
        if s:
            text = text.replace(s, "[masked]")
    for i, p in enumerate(_PATTERNS):
        text = p.sub(r"\1\2[masked]" if i == 3 else "[masked]", text)
    return text


def phase(status: str) -> str:
    """'info', 'vllm', 'served', 'exited' or '' from the wrapper's status line."""
    m = re.search(r"phase (\w+)", status)
    return m.group(1) if m else ""


def error_lines(log: str, limit: int = 12) -> list[str]:
    keys = ("error", "traceback", "exception", "vllm_exit", "killed", "out of memory", "cuda")
    hits = [ln.strip() for ln in log.splitlines() if any(k in ln.lower() for k in keys)]
    return hits[-limit:]
