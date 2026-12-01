# M0: metrics audit (validate before trusting)

> Simulated engagement, synthetic data. Written 2026-11-23. Read-only on Stage 9 at `97f6b1f`. No model call, no cost.
> Numbers come from `results/s9-profile-2026-11-23/` (made by `scripts/s9_profile.py` from Stage 9's stored files;
> the manifest lists every file read with its SHA-256) unless another source is named.

## Verdict in one paragraph

Stage 9's **quality and cost numbers can be trusted** as stored: three independent records of spend agree exactly on
every decision run, and every one of the 896 held-out model turns in the ledger matches its case's token totals.
Its **latency numbers can't be used as a baseline for Stage 11**: there is no time to first token, no time between
tokens, no per-turn timing on disk, no queueing, nothing above concurrency 1, and arm C's "latency" is defined
differently from arms A and B. Stage 11 keeps Stage 9's quality definitions and writes new latency definitions
(section 6), measured from M2 on.

## 1. Every latency metric Stage 9 records

| # | Name, where | Starts | Ends | Clock, side | Includes | Resolution | Kept on disk? |
|---|---|---|---|---|---|---|---|
| L1 | `latency_s`, S9-C (`evaluations/journey.py:475`) | `run_loop` starts the loop (`app/ai/harness.py`) | loop returns | `time.monotonic`, server side, in the worker process | Every model call (network to the provider included), every tool call, step writes to SQLite, cancel checks. **Not** the rules engine, case load or approval. The **longest** AI run in the case when a case has two (21 of 240) | ms | Yes, `results.jsonl` |
| L2 | `latency_s`, S9-A and S9-B (same line, fallback) | `perf_counter` before the case loads | after the scripted agent's work is flushed | `perf_counter`, in process | The whole scripted case, engine and DB included | ms | Yes |
| L3 | `AiStep.elapsed_ms` per model or tool call (`app/ai/loop.py`) | before the call | after it | `monotonic` | One call | ms | **No**: disposable SQLite per benchmark run |
| L4 | GenAI span per model call (`app/observability/model_calls.py`) | span start | span end | OpenTelemetry | One call, no content | ns | Only if a collector is configured; none in the benchmark |
| L5 | Load test "investigation latency" (`scripts/load_test.py:140-161`) | client sends `POST …/investigation` | a poll sees the job is no longer queued or running | `perf_counter`, **client side** | Queue wait, worker, HTTP. **Mock model only** | Polls every 0.5 s, so up to +0.5 s | Yes, CSV |
| L6 | Load test API latency (`scripts/load_test.py:102-110`) | request sent | response | client side | One HTTP request | ms | Yes, CSV |
| L7 | Scripted step timings (`benchmarks/agents/*_scripted.py`) | step start | step end | `perf_counter` | A scripted agent's step; **not human time** | 0.1 ms | In results |
| L8 | Metrics page "minutes to close" (`app/services/metrics.py`) | first case event | last case event | UTC text, seconds | The whole case, business process time | 1 s | App DB |
| L9 | H5 "investigation latency p95" (`evaluations/decide.py:213`) | L1 values pooled over the 3 live runs | | | All 240 case-runs | | Report text |

**Missing:** time to first token (TTFT), inter-token latency (ITL), per-turn end-to-end time kept on disk, time
waiting for model capacity, tokens per second, and the moment the proposal passes validation ("validated
draft-ready"). L1 ends at loop return, which is a few writes after validation, so it is close to draft-ready time at
concurrency 1, but it is not defined as that.

## 2. Every cost metric Stage 9 records

| # | Name, where | Definition | Notes |
|---|---|---|---|
| C1 | `ModelPrice.cost_microusd` (`app/ai/config.py`) | input × input price + output × output price, **rounded up** to a whole micro-dollar, per turn | List price from `config/ai/hg-demo.yaml` (Haiku 5.5: $0.10 / $0.50 per million, checked 2026-11-06). Cache tokens are read (`Usage`) but **not priced** |
| C2 | `AiRun.cost_microusd`; results `cost_usd` | sum of C1 over the run; per case = sum over the case's runs | |
| C3 | manifest `total_cost_usd` | sum of C2 over the run's cases | |
| C4 | spend ledger `cost_usd` (`evaluations/spend.py`, `live_model.py`) | C1 per call, appended before the next call | Append-only, never reset; the cap's source of truth |
| C5 | `AiSpend` day and month (`app/ai/harness.py`) | running total per UTC day and UTC month | For caps in the app, not the benchmark |
| C6 | H5 "cost per correct case" (`evaluations/decide.py`) | pooled spend of 3 runs ÷ correct case-runs (234) | Registered limit $0.02 |
| C7 | Metrics page "AI cost per case" | spend ÷ cases **that had an AI run** | A different denominator from C6 |
| C8 | Business value "model cost per case" (`evaluations/business_value.py`) | mean of C2 per case, **re-weighted** by scenario mix | Then × monthly volume, a projection |

**Missing for Stage 11:** any fixed cost (GPU hours, idle time, cold starts, storage), cost per *validated draft*,
priced cache reads, and the provider's invoice (C1 to C4 are list-price estimates; the console is the record).

## 3. What was checked, and what it showed

| # | Check | Result | Source |
|---|---|---|---|
| 1 | C3 vs C2 vs C4 on every stored live run | **Equal to the micro-dollar** on all three held-out runs, all stress, fairness, the lost-response pass and the three ablations | `results/s9-profile-2026-11-23/summary.md`, cost table |
| 2 | Same, on `c-live-dev` and `c-live-validation` | **Ledger holds about twice the stored run:** dev $0.361536 in the ledger (780 rows) vs $0.180425 stored (100 cases); validation $0.100262 vs $0.048533. Consistent with Stage 9's own log: a first-action measurement bug found on live dev was "fixed, re-run" (Stage 9 `docs/verification-log.md`, Milestone 10, row 6). So the ledger counts spend from a run that was replaced, under the same name. Validation's cause isn't stated there; not confirmed | same |
| 3 | Per-turn tokens match per-case tokens | 896 ledger turns assigned to 240 case-runs, **0 mismatches, 0 rows left over** | same |
| 4 | Per-turn timing from ledger timestamps | Not usable: stamps are whole seconds, and 6 consecutive turns share a second | same |
| 5 | Percentile method | Stage 9 takes index `int(0.95 n)`. On the 240 held-out values: **11.577 s** (Stage 9 method) vs **11.500 s** (nearest rank). The difference is small, but Stage 11 states one method: nearest rank | `profile.json` |
| 6 | H5's wording | Reads "p95 11.58 s, over 234 correct cases". The p95 is over **all 240** case-runs; 234 is the cost denominator. A wording issue, not a wrong number | `evaluations/decide.py:205-218` |
| 7 | "Script time" row in `comparison.md` | Puts L1 (S9-C) next to L2 (S9-A, S9-B). They measure different spans, so the row can't compare arms | section 1 |
| 8 | What `*-heldout-lost` runs are | A fault-injection pass, `fault: commit_then_lost` (a response lost after a commit), excluded from H1 to H6. Its latency includes fault handling, so Stage 11 excludes it from any baseline | run manifests |
| 9 | Concurrency of every live run | 1 (manifests) | manifests |
| 10 | How much of the output is thinking | Can't tell. Haiku 5.5 runs adaptive thinking (`app/adapters/anthropic_model.py`), and thinking is billed as output, but the stored usage has one output count | adapter docstring |

## 4. Time zones and clocks

- Durations use monotonic clocks (`time.monotonic`, `perf_counter`), so clock changes can't distort them. Good.
- Wall-clock stamps are UTC text: `utc_now()` to the second, `utc_now_precise()` to the ms (`app/clock.py`). Run
  manifests and the ledger use whole seconds.
- Business dates (checkout, waiting periods) come from the property's own clock (`app/domain/business_time.py`),
  never from the server. Not relevant to serving latency, but no Stage 11 metric may mix the two.
- Spend caps reset on UTC day and month boundaries (C5). Stage 11's caps are totals for the stage, not per day.

## 5. Are peaks covered?

**No.** Every live run was one case at a time. The only load test used the mock model, so it measured the app and
the worker, not model queueing or provider rate limits. Stage 9's declared peak (about 45 cases a day, a 3× day) was
never tied to an hourly arrival rate. Stage 11 has to declare one (`targets.yaml`) and measure at it.

## 6. Stage 11 definitions (used from M2 on)

All durations from monotonic clocks; stamps in UTC with milliseconds. Each request writes one line per event to
`results/<run-id>/events.jsonl`, so every metric can be recomputed. Percentiles: **nearest rank**, with `n` stated.

| Metric | Definition | Side |
|---|---|---|
| **Validated draft-ready time (VDR)** | From the request (sequential: the investigation is queued; load: arrival at the driver; from M4: the gateway accepts it) to the end of the investigation handler that stored a validated draft (D-005: everything the agent waits for, the draft stored and visible). The moment validation passed is recorded too (`validated_ms`). If the loop ends without a validated draft, the request has **no** VDR and counts as "no draft" (the rules result stands); it is never dropped from the denominator | server |
| Breakdown (D-005) | Per request, the union of each kind's intervals inside the handler: `model` (provider calls), `retrieval` (customer-system reads and policy searches), `validation` (`problems_with`), `write`, and `other` (the rest); plus `queue` before the handler. Parts add up to the handler time | server |
| VDR, client view | Same end point, seen by the load generator, including network and queue | client |
| Queue wait | Gateway accept to the first model call | server |
| Per-turn E2E | Request sent to the provider to the full response | server |
| TTFT | Request sent to the first streamed token of a turn (streaming modes and self-hosted servers only) | server |
| ITL | Mean gap between streamed tokens after the first, per turn | server |
| Turns per draft | Model calls before validation passes | server |
| Draft rate | Requests with a validated draft ÷ all requests | server |
| Goodput | Validated drafts per minute that also meet the VDR target | server |
| Overload responses | 429 and 503 with `Retry-After`, counted by reason | gateway |
| Cost per correct draft | All spend for the run (API tokens at dated list prices, plus GPU seconds × dated price, plus idle time while provisioned) ÷ correct drafts | ledger |
| Correct draft | Primary: the proposal passes validation **and** the case succeeds (Stage 9's definition of case success, unchanged). Wording quality is reported separately (owner's blind labels) | scoring |

Stage 9's quality metrics are kept unchanged: case success, final ledger, correct first action, false approvals,
false denials, duplicate credits, unauthorized actions (`evaluations/scoring.py`).

## 7. What this changes in the plan

1. M2 must measure arm A again, with per-turn timing, before any comparison. Stage 9's 11.5 s p95 is a reference
   point, not the baseline.
2. Spend is recorded per request in Stage 11's own ledger, and a re-run gets a new run ID, so the ledger and the
   stored runs can't drift apart (finding 2).
3. Thinking tokens: arm A runs as is (adaptive thinking on). The plan records whether the API reports thinking
   separately; if it doesn't, output tokens are compared as billed.
