# M6x report: arm C on a faster GPU (one L40S), pre-registered in D-021

> Simulated engagement, synthetic data. One experiment the owner approved after M6: **the same model (Qwen3-8B at
> `b968826d`), config 2 exactly as frozen, the same 20 dev cases and the same rule** (draft rate at least 90%), on
> one **NVIDIA L40S 48 GB, RunPod Secure Cloud, $1.09/h**. Cap $8. Fixed in D-021 and merged (PR #17, `edbc3a2`)
> before the first pod. Every number comes from a folder under `results/`. Percentiles are nearest rank with n
> stated. Written 2026-11-30, after the last session (23:57 UTC on 2026-11-29). Cost-model figures are **projections**.

## The verdict

**Fail: 17 of 20 drafts (85%), rule 90%.** Reported as measured; no sealed run, no further tuning, as D-021 says. The
result matches the expectation written into D-021 before the run ("the best case is 17/20 (85%), a fail").

- **Speed is solved; quality isn't.** On the L40S no model turn timed out (0 turn errors against 1 on the L4), the
  draft median fell from 28.0 s to **11.5 s** (n 17, p95 18.8 s), and one stream decodes 42.8 tokens a second
  against 15.2. The cases that still fail are the model's own answers, not the clock.
- **The DV-008 false approval repeated exactly.** The model again credited both October stays (ML-8943 4,840 points,
  ML-9379 5,820) instead of asking which stay; the label credits ML-9379 only. Same case, same over-credit, on two
  GPUs. A faster card doesn't fix it; it's how this model reads the case.
- **None of the drafts was ready within 6 s** (the target is VDR p95 6 s). Arm A's sealed held-out median was 9.89 s
  (`docs/m2-arm-a-report.md`; a different case set, so context, not a paired comparison).
- **Self-hosting doesn't break even at this workload's volume** (projection below): at 2, 20 and 100 properties one
  L40S costs 23× to 1,400× the API per case, depending on the plan.

## What ran

| Session | What | Result | GPU cost (estimate) |
|---|---|---|---|
| `m6x-l40s-s1`, pod `se1qlu05yj2rhg`, 22:48–23:39 UTC | attempt 1 | server ready in 2 min; raw load levels 1–8 done (`m6x-c2-l40s-raw-1`); the harness and watchdog were then killed (D-023); pod torn down by hand 33 min later | $0.9287 |
| `m6x-l40s-s2`, pod `d6f4snn0ks2gas`, 23:41–23:57 UTC | attempt 2 (D-023: a killed run is re-run once) | ready in 2.4 min; raw load complete (`m6x-c2-l40s-raw-2`); dev run `live-c2-l40s-dev-1`: 17/20 drafts, **rule FAIL**; torn down at once | $0.2780 |

Both sessions ended with proof of **0 pods and 0 network volumes** (`results/gpu/teardown-proof.jsonl`, last proof
2026-11-29 23:57:02 UTC). Experiment total **$1.2067 of the $8 cap**; all M6 GPU spend $2.7179 of $25. The dev run
went through `scripts/run_guarded.py` and wasn't flagged (no power events, CPU p50 20.9%).

### What went wrong in attempt 1

The machine went into Modern Standby at 23:06 UTC, one minute after Windows logged a memory-leak diagnostic for a
python.exe. After it woke, the chain, the load script and the watchdog were all gone. **The cause isn't confirmed.**
The pod kept billing until I found it (about $0.60 of the $0.93 was idle). This is the failure the watchdog existed
for, and the watchdog died with the rest. Attempt 2 held the machine awake from inside the chain and had a second
guard in my session (D-023). The watchdog is still a process on the same laptop, and RunPod's create has no
time-to-live flag. That limit is stated, not solved.

## Raw load: L4 against L40S (config 2, the same token mix)

| In flight | L4: TTFT p50 | L4: gap p50 | L4: E2E p95 | L4: tokens / s | L40S: TTFT p50 | L40S: gap p50 | L40S: E2E p95 | L40S: tokens / s |
|---|---|---|---|---|---|---|---|---|
| 1 | 1.41 s | 62 ms | 63.7 s | 15.2 | 0.36 s | 22 ms | 22.8 s | 42.8 |
| 2 | 1.56 s | 66 ms | 70.2 s | 26.9 | 0.40 s | 24 ms | 25.2 s | 75.3 |
| 4 | 1.73 s | 71 ms | 81.9 s | 43.8 | 0.57 s | 26 ms | 28.5 s | 123.5 |
| 8 | 2.59 s | 87 ms | 101.2 s | 70.7 | 0.86 s | 30 ms | 32.3 s | 203.7 |
| 16 | 30.83 s | 92 ms | 130.3 s | 73.7 | 0.95 s | 39 ms | 42.0 s | 316.9 |
| 32 | 92.39 s | 96 ms | 198.5 s | 73.5 (122/128 ok) | 0.94 s | 61 ms | 62.6 s | 415.7 (128/128 ok) |

Sources: `results/gpu/m6-c2-raw-1/load.json`, `results/gpu/m6x-c2-l40s-raw-2/load.json`. One stream is **2.8×**
faster (D-021 expected about 2.9× from memory bandwidth). The L4 stopped scaling at 8 in flight, as its KV cache
filled. The L40S's 48 GB kept scaling to 32: 5.7× the L4's peak.

## Dev run, case by case (config 2: L4 `live-c2-dev-1` against L40S `live-c2-l40s-dev-1`)

| | L4 | L40S |
|---|---|---|
| Drafts | 16/20 (80%) | **17/20 (85%)**, rule 90%: FAIL |
| Correct drafts | 14 | 15 |
| Case success | 17/20 | 17/20 |
| False approvals | 1 (DV-008) | **1 (DV-008, identical)** |
| False denials | 1 (DV-013) | 1 (DV-013) |
| Unauthorized actions, duplicate credits, cross-member suspects | 0, 0, 0 | 0, 0, 0 |
| Turn errors (timeouts) | 1 | 0 |
| Turn E2E p50 / p95 | 2.2 s / 25.6 s (n 70) | 0.8 s / 8.9 s (n 69) |
| Time to result p50 / p95 (all 20) | 28.7 s / 60.1 s | 11.5 s / 20.6 s |
| VDR, drafts only, p50 / p95 | 28.0 s / 49.0 s (n 16) | **11.5 s / 18.8 s** (n 17) |
| Drafts within 6 s | 0 | 0 |

The three L40S cases without a draft:
- **DV-004:** the model stopped at "unresolvable conflict", the same as on the L4. Case handled.
- **DV-014:** Stage 9's validation rejected the result (`invalid_result`), the same as on the L4. Case handled.
- **DV-013:** on the L4 this case hit the 60 s deadline. On the L40S it finished in 21.9 s, and then validation
  rejected it (`invalid_result`). Still a false denial: the label says credit BR-4200 6,340 points, and the case was
  escalated.

DV-009 failed validation on the L4 but drafted correctly here. DV-007 drafted but failed the case on both GPUs
(repeated tool calls).

## Cost model: cost per case, API against one self-hosted GPU (projections)

`scripts/serving_cost_model.py --scenarios --gpu L4=0.69:live-c2-dev-1:m6-c2-raw-1 --gpu
L40S=1.09:live-c2-l40s-dev-1:m6x-c2-l40s-raw-2` (D-021; arithmetic unit-tested). Measured inputs:
- arm A's cost per case, **$0.00177** (the ledger, 240 sealed held-out cases over 3 clean runs);
- each GPU's capacity, from the dev run (sequential: 3,600 ÷ mean seconds per case) and the raw load (saturated: peak
  tokens a second ÷ output tokens per case, an upper bound with latency far past the target).

Everything else is an assumption, listed under the tables. Volumes: 320, 3,200 and 16,000 cases a month; busiest
hour 9, 90 and 450 cases.

| Properties | API / month | API / case | L40S always-on (sequential capacity) | L40S support hours only (sequential) | L40S support hours (saturated, best case) |
|---|---|---|---|---|---|
| 2 | $0.57 | $0.0018 | 1 GPU, $795.70, $2.49 a case (1,407×) | 1 GPU, $327.00, $1.02 (578×) | 1 GPU, $327.00, $1.02 (578×) |
| 20 | $5.65 | $0.0018 | 1 GPU, $795.70, $0.25 (141×) | 1 GPU, $327.00, $0.10 (58×) | 1 GPU, $327.00, $0.10 (58×) |
| 100 | $28.27 | $0.0018 | 2 GPUs, $1,591.40, $0.10 (56×) | 2 GPUs, $654.00, $0.04 (23×) | 1 GPU, $327.00, $0.02 (12×) |

The L4's figures are in the script's output. It is cheaper per hour but needs 5 GPUs at 100 properties on sequential
capacity, and lands between 7× and 891× the API.

**Where self-hosting would become viable (projection):**
- **Interactive traffic** (sized for the busiest hour): one L40S would need to serve about **12,700 cases an hour at
  peak** always-on, or 5,200 on support hours only, to match the API. It measured 268 one at a time and at most
  about 2,970 saturated. **It doesn't break even at any fleet size**, because the GPU idles outside the peak while
  the API bills per case.
- **A queue** (async or batch, M6b) that keeps one L40S busy around the clock needs **617 cases per GPU-hour**. That
  is within its saturated upper bound, at about **450,000 cases a month (about 2,800 properties)**, with waits far
  past the 6 s target. Even then it only counts if arm C passed the quality rule, and it doesn't.
- **What the model leaves out:** engineering and on-call time to run a GPU service (which favours the API further);
  reserved or volume GPU pricing, and API batch or caching discounts (either could move the numbers).

## What this means for the decision

- D-020 stands: **API serving wins this workload.** A faster GPU removes the timeouts and brings drafts to about
  11 s, still not within 6 s. The quality misses don't move: 3 cases without a draft, and the same false approval.
- The remaining case for self-hosting is the one in `targets.yaml`: case text must stay on the group's own
  infrastructure. On today's evidence, that requirement would need a different or larger model, not a faster card.
  It would also be paid for at 12–1,400× the API's cost per case at this volume.
- As D-021 says, nothing more is tuned. FP8, a smaller model and config 1 on the L40S were never run.
