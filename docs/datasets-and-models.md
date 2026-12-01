# Datasets and models

Every dataset and model Stage 11 uses, where it came from, and its licence. Simulated engagement: all data is
synthetic. Downloaded files are stored outside git (`models/`, git-ignored) and checked against published hashes.

## Datasets

| Name | What | Source | Licence | Check |
|---|---|---|---|---|
| Stage 9 v1 (dev, validation) | Public tuning splits: 100 + 30 synthetic cases | Stage 9's generator, seed 20261102, pinned clone `97f6b1f` | MIT (Stage 9 repo) | Regenerated into `eval/_s9v1_work/`, checked against Stage 9's committed manifest (`s11/datasets.py`) |
| Stage 11 sealed (held-out, stress) | Comparison set: 80 + 30 synthetic cases, 13 documents | Stage 9's generator, seed [private seed] (D-002) | MIT (this repo) | `eval/sealed/manifest.json`; `eval/seal.py --verify` |

## Models

| Use | Model | Source | Revision / tag | File | Size (bytes) | SHA-256 | Licence |
|---|---|---|---|---|---|---|---|
| Arm A and arm B's API share | Claude Haiku 5.5 (`claude-haiku-5-5`) | Anthropic API | n/a (hosted) | n/a | n/a | n/a | Anthropic commercial terms |
| Local behaviour tests (M4, M6 prep) | Qwen2.5-1.5B-Instruct, GGUF Q4_K_M | https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF (the publisher's own repo, not gated) | `91cad51170dc346986eccefdc2dd33a9da36ead9` | `qwen2.5-1.5b-instruct-q4_k_m.gguf` | 1,117,320,736 | `6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e` (matches the repo's published LFS hash) | Apache-2.0 |
| Arm C (M6; downloaded by the pod, never to this laptop) | Qwen3-8B (bf16 safetensors, 5 shards) | https://huggingface.co/Qwen/Qwen3-8B (the publisher's own repo, not gated) | `b968826d9c46dd6066d109eabc6255188de91218` (D-013) | `model-0000{1..5}-of-00005.safetensors` | about 16.4 GB of weights | checked by the Hugging Face client against the revision's LFS hashes | Apache-2.0 (model card, read 2026-11-28) |

## Tools

| Tool | Version | Source | File | Size (bytes) | SHA-256 | Licence |
|---|---|---|---|---|---|---|
| llama.cpp (llama-server, CPU) | `v1.1.0` = build `b12774` (the stable release names its build in `nightly-tag.txt`) | https://github.com/ggml-org/llama.cpp/releases/tag/b12774 | `llama-b12774-bin-win-cpu-x64.zip` | 25,288,075 | `44b70b20f3374eec3d16a002beceefef33cc3565678caeb3eea5f6cacba61836` (matches GitHub's published asset digest) | MIT |
| vLLM server image (arm C, runs on the pod only) | `v0.34.0` (2026-11-16), pulled by digest | https://hub.docker.com/r/vllm/vllm-openai | `vllm/vllm-openai@sha256:20fdb089…1ce1` (D-013) | about 10 GB (amd64) | `20fdb089454afbb324efa4110a2c025ff7b27cc1a086e07aa580b18df8ad1ce1` (Docker Hub digest) | Apache-2.0 |
| runpodctl (RunPod CLI, M6) | `v3.1.1` (`3.1.1-72afce1`) | https://github.com/runpod/runpodctl/releases/tag/v3.1.1 | `runpodctl-windows-amd64.zip` | 7,407,988 | `e15e62443c2270fdef4bd593f7b4303534aa4f0fdeaa411e58670423d85f740e` (matches GitHub's digest and the release's `checksums_3.1.1_sha256.txt`) | GPL-3.0 (run as a tool, never redistributed: `tools/` is git-ignored) |

`runpodctl` downloaded 2026-11-28 with the owner's approval ("Yes, approve runpodctl"); stored in
`tools/runpodctl-v3.1.1/`.

Downloaded 2026-11-27 with the owner's approval (2026-11-27: "llama.cpp Windows CPU build … one small GGUF model").
Total about 1.14 GB, under the owner's 2 GB limit. Stored in `models/llama.cpp-b12774/` and
`models/qwen2.5-1.5b-instruct/`, both git-ignored.

The local model is for **behaviour only**: does the gateway and the arm C adapter work against a real
OpenAI-compatible server, do tool calls parse. It is far smaller than arm C's model, runs on a shared laptop CPU, and
gives no quality, latency or capacity numbers for any decision.
