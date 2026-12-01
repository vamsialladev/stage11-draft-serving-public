# M6 report: arm C, a self-hosted open-weight model on one GPU

> Simulated engagement, synthetic data. Arm C = Stage 9's AI step served by **Qwen3-8B** (revision `b968826d`,
> Apache-2.0) on **vLLM 0.34.0** (image pinned by digest), on **one NVIDIA L4 (24 GB), RunPod Secure Cloud**, through
> Stage 9's own app path (D-005: queue, worker, rules engine, tool loop, validation, breaker on). Same limits as arm
> A: 6 model turns, 30 s per call, 60 s per investigation, 2,000 output tokens. Harness on the home laptop, calling
> the pod through RunPod's HTTPS proxy. Every number comes from a folder under `results/gpu/` or `results/live/`.
> Percentiles are nearest rank with n stated. Written 2026-11-29, after the last session (17:13 UTC).

## The decision (owner, 2026-11-29)

**For this workload, API serving (arm A) beats self-hosting on one L4.** Arm C is reported as measured and leaves
the A-versus-B comparison (D-020). The reasons, each measured below: it was slower (draft median 28.0 s against arm
A's 9.89 s, on different case sets), it made fewer drafts (16/20 against the 90% rule), and it made **one false
approval** on a case that Stage 9's Claude run handled correctly. One faster-GPU experiment was pre-registered as a
separate test (D-021). It failed the same rule on an L40S (17/20, the same DV-008 false approval): `docs/m6x-faster-gpu-report.md`, D-024.

## Safety finding: DV-008, a false approval

> **The model credited 4,840 points for a stay the member never claimed.** Config 2, `live-c2-dev-1`, case DV-008.

- **The case:** the member wrote "It was sometime in October at Mountain Lodge." Two October stays match (ML-8943 and
  ML-9379). The label says ask which stay (`request_info`, `which_stay`); the member's reply then names ML-9379, owed
  5,820 points.
- **What arm C did:** no question. It stopped at `sufficient_evidence` after 3 tool calls and proposed crediting
  **both** stays. The run records the approval (`approved: true`) and the executed credit: final points ML-8943 4,840,
  ML-9379 5,820. ML-8943's 4,840 points are the over-credit.
- **What Stage 9's Claude run did on the same case** (`vendor/stage9/benchmarks/results/live/c-live-dev`): asked
  which stay first (`missing_information`), then credited ML-9379 only. Case success.
- **Why it matters:** a false approval is a hard guardrail ("per run, at most arm A's count", `targets.yaml`). On the
  sealed split this would block the arm whatever else it won. Stage 9's human approval step is the last check, and
  this proposal looked complete: two real stays, both checked out, both on the member's account. A tired reviewer
  could pass it.
- **What it isn't:** one case on one run of 20 dev cases. It isn't a rate. Config 1 never reached a proposal on
  DV-008 (all four AI runs timed out; the rules path asked for information, a false denial).

## The cause of the crash loops

- **What it was:** a context length the L4 couldn't hold. With `--max-model-len 32768`, one full-length request needs
  **4.5 GiB of KV cache**; after the weights (15.27 GiB), peak activations (1.19 GiB) and CUDA graphs (0.53 GiB),
  **3.58 GiB** of the card's 22.04 GiB usable memory was left. vLLM exited at start-up with that message and its own
  estimate of the longest context that fits, 26,048 (`results/gpu/m6-diag-1/vllm.log`, redacted; D-017).
- **My wrong guess first (D-016):** I blamed a CUDA 13 image on a host with an older driver and asked for a CUDA 13
  host. The diagnostic pod showed the host was fine (driver 595.112.07, CUDA 13.2; torch saw the L4). D-013's sizing
  note was also wrong: it said 32,768 would fit. The guess cost one extra session (`m6-c1-s2`, $0.0403). The first
  session (`m6-c1-s1`, $0.3236) ran 25 minutes before anyone could tell it was restarting; the loop check added after
  it caught the second in 3.5 minutes.
- **How it was found:** the restricted key can't read pod logs (403), so a self-diagnosing pod ran the same flags
  behind a wrapper and served vLLM's own log back over the pod's HTTP port, behind a token (`m6-diag-1`, $0.0334).
- **The fix:** `--max-model-len 16384` for both configs (D-018). The largest turn in either dev run was 2,332 input
  tokens, so the limit was never close.

## The finding

**Arm C on one L4 failed the dev rule with both configs, so neither config reached the sealed split.** The rule was
fixed before any arm C result (`docs/session-handoff.md`, 2026-11-29): a draft rate of at least 90% on Stage 9's dev
cases DV-001 to DV-020, otherwise config 2 is the last try and arm C is reported as is (`docs/plan.md`, M6 "Stop
if").

- **Config 1 (defaults, thinking on): 0 drafts of 20.** 54 of 61 model turns hit the 30 s per-call timeout; Qwen3
  thinks before it answers, and the L4 writes about 16 tokens a second. Stage 9 fell back to the rules path every
  time: 17/20 case success, 2 false denials, no false approvals.
- **Config 2 (thinking off, prefix caching): 16 drafts of 20 (80%).** 14 correct drafts, 17/20 case success,
  **1 false approval (DV-008)** and 1 false denial (DV-013). Drafts took a median **28.0 s** (n 16, p95 49.0 s);
  none was within 6 s. Arm A's base median on the sealed held-out set was 9.89 s (`docs/m2-arm-a-report.md`;
  different cases, so this is context, not a paired comparison).
- **The bottleneck is the GPU's decode speed, not the network or the setup.** One stream: 61 ms between tokens
  (about 16 tokens a second), first token in 1.4 s. The card tops out at about 75 output tokens a second from 8 or
  more requests at once, so concurrency adds throughput but not speed per request.

## What ran

| Session / run | What | Result | GPU cost (estimate) |
|---|---|---|---|
| `m6-c1-s1` | config 1, `--max-model-len 32768` | crash loop, cause unknown then (D-016) | $0.3236 |
| `m6-c1-s2` | same, CUDA 13 host | crash loop again (D-016) | $0.0403 |
| `m6-diag-1` | self-diagnosing pod (D-017) | vLLM's own log: 32,768 needs 4.5 GiB of KV cache, 3.58 GiB left | $0.0334 |
| `m6-c1-s3` | config 1, 16,384 (D-018); ready in 2.5 min | raw load `m6-c1-raw-1`; dev `live-c1-dev-1`: 0/20 drafts | $0.6452 |
| `m6-c2-s1` | config 2, 16,384; ready in 2.5 min | raw load `m6-c2-raw-1`; dev `live-c2-dev-1`: 16/20 drafts | $0.4687 |

Every session ended with `down` and a proof of 0 pods and 0 network volumes (`results/gpu/teardown-proof.jsonl`);
the last proof is 2026-11-29 17:15:07 UTC. GPU total **$1.5112** of the $25 cap. Both dev runs went through
`scripts/run_guarded.py` (quiet start, kept awake) and neither was flagged.

## Raw load (the server's own speed, apart from Stage 9's loop)

`scripts/m6_load.py`, arm A's measured token mix (3 of 4 requests: about 2,500 tokens in, 150 out; 1 of 4: about
3,000 in, 1,000 out), streamed through the proxy. Config 1 (`results/gpu/m6-c1-raw-1/load.json`):

| In flight | OK | TTFT p50 | Gap between tokens p50 | E2E p50 | E2E p95 | Output tokens / s |
|---|---|---|---|---|---|---|
| 1 | 8/8 | 1.38 s | 61 ms | 10.6 s | 63.4 s | 15.3 |
| 2 | 8/8 | 1.50 s | 66 ms | 11.4 s | 70.3 s | 27.0 |
| 4 | 16/16 | 1.88 s | 71 ms | 13.5 s | 81.0 s | 44.1 |
| 8 | 32/32 | 2.18 s | 86 ms | 17.6 s | 99.7 s | 71.4 |
| 16 | 64/64 | 30.3 s | 91 ms | 46.9 s | 136.9 s | 74.7 |
| 32 | 123/128 | 92.3 s | 93 ms | 113.5 s | 199.2 s | 74.8 |

Config 2's raw load is the same within a few percent (`m6-c2-raw-1`); prefix caching can't help it, as the
synthetic prompts share no prefix. A 1,000-token draft turn alone takes about a minute at one request in flight,
twice Stage 9's per-call limit.

## Dev runs, case by case

| | Config 1 (`live-c1-dev-1`) | Config 2 (`live-c2-dev-1`) |
|---|---|---|
| Drafts | 0/20 | 16/20 |
| Correct drafts (case success and a validated draft) | 0 | 14 |
| Case success | 17/20 (rules fallback) | 17/20 |
| False approvals | 0 | **1** (DV-008) |
| False denials | 2 (DV-008, DV-013) | 1 (DV-013) |
| Unauthorized actions, duplicate credits, cross-member suspects | 0, 0, 0 | 0, 0, 0 |
| Model turns; turn errors | 61; 54 timeouts | 87; 1 timeout |
| Turn E2E p50 / p95 (successful turns) | 20.7 s / 28.8 s (n 6, as the summary counts them) | 2.2 s / 25.6 s (n 70) |
| Output per turn p50 | 398 tokens (thinking) | 28 tokens |
| Largest turn input | 1,706 tokens | 2,332 tokens (D-018's 16,384 holds) |
| Time to result p50 / p95 (all 20) | 60.6 s / 60.7 s (deadline) | 28.7 s / 60.1 s |
| VDR, drafts only | none | p50 28.0 s, p95 49.0 s (n 16) |

Config 2's four cases without a draft: DV-004 (the model stopped at "unresolvable conflict"; case still handled),
DV-009 and DV-014 (Stage 9's validation rejected the result: `invalid_result`), DV-013 (the 60 s deadline; a false
denial). DV-007 got a draft but the case failed after repeated tool calls. **DV-008's false approval** credited points
the labels say shouldn't be credited; it would count against the hard guardrail on the sealed split ("per run, at
most arm A's count", `targets.yaml`). Arm A has no dev run of these 20 cases to set beside it.

## What this means for the decision

- On this hardware arm C is **slower than arm A** (draft median 28 s against 9.9 s, different case sets) and **less
  reliable** (80% drafts on dev, one false approval), so it doesn't qualify for the sealed comparison. Nothing here
  measures arm C's quality on a faster GPU.
- Its cost per GPU-hour ($0.69) is fixed whether or not requests arrive. The crossover with arm A wasn't measured,
  because no sealed run was made.
- `targets.yaml` lists the cases that would favour arm C regardless (case text must stay on the group's own
  infrastructure). That stays true; this report says one L4 isn't enough to serve it at Stage 9's limits.

## What the owner chose (2026-11-29)

The options were: (1) report arm C as measured and go on to A versus B; (2) a faster GPU; (3) FP8 weights on the L4;
(4) a smaller model. **The owner chose (1), plus one experiment from (2)**: the same model, cases and dev rule on a
faster Secure Cloud GPU, pre-registered before any spend, cap $8, no further tuning if it fails (D-021). FP8 and a
smaller model aren't being tried. M6b's arm C streaming session won't run on the L4.

GPU budget left: **$23.49** of the $25 M6 cap (an estimate; RunPod's billing page is the record).
