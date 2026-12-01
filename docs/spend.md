# Spend

Caps set by the owner: **GPU $40, API $10, total hard stop $60.** Warn the owner at 80% of any cap
(GPU $32, API $8, total $48). Every paid step needs the owner's approval first, with its cost estimate and teardown
command. The provider's own console is the record of what was charged; this page tracks estimates and receipts.

| Date | Step | Kind | Approved by owner | Estimate | Actual | Running total |
|---|---|---|---|---|---|---|
| 2026-11-23 | Step 0 inspection | none | n/a | $0.00 | $0.00 | $0.00 |
| 2026-11-23 | M0, M1, M3 drafts, plan (read-only profile of stored results) | none | n/a | $0.00 | $0.00 | $0.00 |
| 2026-11-25 | M1.5 sealed split (offline generator, local uv cache) | none | n/a | $0.00 | $0.00 | $0.00 |
| 2026-11-26 | M2 offline build (mock model only) | none | n/a | $0.00 | $0.00 | $0.00 |
| 2026-11-26 | M2 approved: arm A paid runs (`docs/m2-paid-run-plan.md`) | API | **yes, up to $2.00** ("Go M2, up to $2") | $1.26 | | |
| 2026-11-26 | `live-a-smoke-1` (2 dev cases, 6 calls) | API | yes | $0.004 | $0.002725 | $0.002725 |
| 2026-11-26 | `live-a-heldout-r1` (80, sealed; HO-xxx to HO-xxx flagged: Modern Standby) | API | yes | $0.14 | $0.146433 | $0.149158 |
| 2026-11-26 | `live-a-heldout-r2` (80, sealed) | API | yes | $0.14 | $0.139711 | $0.288869 |
| 2026-11-27 | `live-a-heldout-r3` **lost**: died on a closed pipe after 287 calls, no result (my error, D-007) | API | yes | $0.14 | $0.132829 | $0.421698 |
| 2026-11-27 | `live-a-heldout-r3b` **lost**: I stopped it after 66 calls without reading its log | API | yes | | $0.028665 | $0.450363 |
| 2026-11-27 | `live-a-heldout-r3c` (80, sealed; **flagged**: sleep at 03:08 UTC, busy machine; kept) | API | yes | $0.14 | $0.146574 | $0.596937 |
| 2026-11-27 | `live-a-heldout-r3c-rerun` (80, sealed; clean) | API | yes | $0.14 | $0.137966 | $0.734903 |
| 2026-11-27 | `live-a-heldout-r1-standby-rerun` (HO-xxx to HO-xxx, clean) | API | yes | $0.01 | $0.012971 | $0.747874 |
| 2026-11-27 | **Owner:** raise arm A's cap to **$2.50 only if a flagged run needs redoing**; ask before going past $2.50 | | | | | |
| 2026-11-28 | **Owner ("resume", AUTOPILOT):** the remaining runs pre-approved **within $2.50**, including re-runs of flagged or killed runs | | | | | |
| 2026-11-28 | `live-a-stress-r1` (30, sealed stress; clean) | API | yes | $0.07 | $0.067008 | $0.814882 |
| 2026-11-28 | `live-a-stress-r2` (30, sealed stress; clean) | API | yes | $0.07 | $0.069689 | $0.884571 |
| 2026-11-28 | `live-a-stress-r3` **killed**: SQLite "database is locked" (over Stage 9's 30 s timeout) while a screen recorder loaded the machine; no result, log kept | API | yes | $0.07 | $0.061216 | $0.945787 |
| 2026-11-28 | `live-a-stress-r3-rerun` (30, sealed stress; clean) | API | yes | $0.07 | $0.068447 | $1.014234 |
| 2026-11-28 | `live-a-burst-r1` **killed**: the session that ran the chain ended after 71 calls; no result | API | yes | $0.05 | $0.031389 | $1.045623 |
| 2026-11-28 | **Owner:** raise arm A's cap to **$3.00, only for re-runs of flagged or killed runs**; ordinary runs stay within $2.50 | | | | | |
| 2026-11-28 | `live-a-burst-r1-rerun` (32 requests, 1 worker; clean) | API | yes | $0.05 | $0.049615 | $1.095238 |
| 2026-11-28 | `live-a-burst-r2` (26 requests; clean) | API | yes | $0.05 | $0.042249 | $1.137487 |
| 2026-11-28 | `live-a-burst-r3` (31 requests; clean) | API | yes | $0.05 | $0.047146 | $1.184633 |
| 2026-11-28 | `live-a-group-w1` (134 requests, 1 worker; clean) | API | yes | $0.23 | $0.206242 | $1.390875 |
| 2026-11-28 | `live-a-group-w2` (134 requests, 2 workers; clean) | API | yes | $0.23 | $0.210639 | $1.601514 |
| 2026-11-28 | `live-a-sweep-1` (32 requests at 1, 2, 4 workers; clean; no 429) | API | yes | $0.05 | $0.051993 | $1.653507 |
| 2026-11-29 | **Owner:** approve the 4-case cross-member re-run with the reply text kept, **up to $0.02** | | | | | |
| 2026-11-29 | `live-a-stress-s03-text-1` (ST-xxx, ST-xxx, ST-xxx, ST-xxx; text kept; clean) | API | yes | $0.01 | $0.006093 | $1.659600 |
| 2026-11-29 | Network probe to the API edge (unauthenticated, 401, nothing billed) | none | n/a | $0.00 | $0.00 | $1.659600 |
| 2026-11-29 | **Owner:** M6 on RunPod Secure Cloud within **$25**, after M2 and a clean guardrail; delete all pods and volumes at the end | | | | | |
| 2026-11-29 | M6 dry run against the local llama-server (two runs, D-015) | none | n/a | $0.00 | $0.00 | $1.659600 |
| 2026-11-29 | `m6-c1-s1`: L4 Secure Cloud $0.69/h, 12:48:45–13:16:53 UTC; **crash-looped, no result** (D-016); torn down, proof 0 pods / 0 volumes | GPU | yes | worst $2.76 | $0.3236 (estimate: listed price × time, rounded up) | $1.983200 |
| 2026-11-29 | `m6-c1-s2`: L4 Secure Cloud $0.69/h, CUDA 13 minimum, 13:20:22–13:23:52 UTC; **crash-looped again, caught in 3.5 min** (D-016); torn down, proof 0 pods / 0 volumes. **M6 stopped: needs the container log** | GPU | yes | worst $2.76 | $0.0403 (estimate) | $2.023500 |
| 2026-11-29 | **Owner:** one unattended self-diagnosing session (about $0.06–0.10), within the $25 cap | | | | | |
| 2026-11-29 | `m6-diag-1`: L4 Secure Cloud $0.69/h, 15:26:44–15:29:39 UTC; **cause found** (KV cache too small for 32,768, D-017); torn down, proof 0 pods / 0 volumes | GPU | yes | worst $0.21 | $0.0334 (estimate) | $2.056900 |
| 2026-11-29 | `m6-c1-s3`: config 1 with 16,384 (D-018), 15:35:53–16:31:59 UTC; raw load + dev: **0/20 drafts, dev rule failed** (D-019); torn down, proof 0 pods / 0 volumes | GPU | yes | worst $4.14 | $0.6452 (estimate) | $2.702100 |
| 2026-11-29 | `m6-c2-s1`: config 2, 16:32:33–17:13:18 UTC; raw load + dev: **16/20 drafts (80%), dev rule failed; M6 ends, arm C reported as is** (D-019); torn down, proof 0 pods / 0 volumes | GPU | yes | worst $4.14 | $0.4687 (estimate) | $3.170800 |

| 2026-11-29 | **Owner:** report arm C as measured (D-020); one faster-GPU experiment, pre-registered, **cap $8** (D-021) | | | | | |
| 2026-11-29 | `m6x-l40s-s1`: L40S Secure Cloud $1.09/h, 22:48:10–23:39:17 UTC; raw load levels 1–8, then the **harness and watchdog were killed** (standby; cause not confirmed, D-023); pod found and torn down by hand, proof 0 pods / 0 volumes | GPU | yes | worst $7.09 | $0.9287 (estimate; about $0.60 of it idle after the harness died) | $4.099500 |
| 2026-11-29 | `m6x-l40s-s2`: attempt 2 (D-023), 23:41:43–23:57:01 UTC; raw load + dev: **17/20 drafts (85%), dev rule failed**; reported as measured (D-024); torn down, proof 0 pods / 0 volumes | GPU | yes | worst $6.87 | $0.2780 (estimate) | $4.377500 |

| 2026-11-29 | **Owner:** go to arm A against arm B, autopilot as before; arm B within the M5 envelope **$0.60** (D-022) | | | | | |
| 2026-11-30 | `live-b-heldout-r1`, `-r2`, `-r3` (80 each, sealed; clean) | API | yes | $0.14 | $0.134373 | $4.511873 |
| 2026-11-30 | `live-b-stress-r1`, `-r2` (30 each; clean); `-r3` **killed** (Stage 9 harness assertion, D-025; kept); `-r3-rerun` (clean) | API | yes | $0.10 | $0.134412 | $4.646285 |
| 2026-11-30 | `live-b-burst-r1`, `-r2`, `-r3` (clean) | API | yes | $0.05 | $0.029133 | $4.675418 |
| 2026-11-30 | `live-b-group-w1`, `-w2` (134 each; clean). **M5 complete**: arm B $0.380995 of $0.60 | API | yes | $0.10 | $0.083077 | $4.758495 |

| 2026-11-30 | **Owner:** arm B rule v3 (privacy decline), dev first, one sealed second look, **cap $0.30** (D-026) | | | | | |
| 2026-11-30 | v2 then v3 on Stage 9's public `s9v1` stress (30 each, `--keep-text`; clean) | API | yes | $0.07 | $0.057670 | $4.816165 |
| 2026-11-30 | `live-b3-stress-second-look-1` (30, sealed, `--keep-text`) and `live-b3-heldout-second-look-1` (80, sealed); clean. **v3 complete**: $0.132764 of $0.30 | API | yes | $0.08 | $0.075094 | $4.891259 |

Lost to my own mistakes so far: **$0.161494** (runs 3 and 3b), plus about **$0.60** of `m6x-l40s-s1` idle after its
harness died (the guard that should have deleted the pod died with it, D-023). Planned envelope per milestone: `docs/plan.md`,
"Spend envelope" (≈ $5.10 API, ≈ $18.60 GPU, ≈ $24 total).

| Cap | Limit | Spent | Left | 80% line |
|---|---|---|---|---|
| M2 arm A (owner's approval; **M2 complete**) | $2.50 (ordinary runs); $3.00 (re-runs of flagged or killed runs only) | $1.659600 | $0.840400 to $2.50 | $2.00 |
| M5 arm B (D-022; **M5 complete**) | $0.60 | $0.380995 | $0.219005 | |
| M5 arm B rule v3 (D-026; complete) | $0.30 | $0.132764 | $0.167236 | |
| API | $10.00 | $2.173359 | $7.826641 | $8.00 |
| GPU | $40.00 (M6 approved: RunPod, **cap $25**, Secure Cloud; **M6 ended**, D-019) | $2.7179 (estimate; RunPod's billing page is the record) | $22.2821 of the $25 M6 cap | $32.00 |
| M6x faster GPU (D-021, inside the M6 cap) | $8.00 | $1.2067 | $6.7933 (experiment ended, D-024) | |
| Total | $60.00 | $4.891259 | $55.108741 | $48.00 |

Killed runs (not my mistakes, kept): `live-a-stress-r3` $0.061216 (SQLite lock under a loaded machine) and
`live-a-burst-r1` $0.031389 (its session ended).

How the chain applies the arm A caps: an ordinary run starts only if total arm A spend plus its run limit is at most
$2.50; a re-run of a flagged or killed run starts only if that sum is at most $3.00.
