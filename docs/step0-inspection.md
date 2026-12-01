# Step 0: what Stage 9 gives Stage 11 (read-only inspection)

> Simulated engagement for a fictional hotel group. Synthetic data only. Written 2026-11-23 by Claude Code (Opus 5.5).
> Nothing here was run against a model, a GPU or a cloud. Every number below is read from a stored Stage 9 file,
> named next to it. M0 recomputes them with a committed script before anything relies on them.

## How Stage 9 was read

- Source: `C:\projects\project1\loyalty-support-modernization`, read only with `git show origin/main:<path>`.
- Pinned commit for Stage 11: **`origin/main` at `97f6b1f`** (2026-11-23). The local checkout is on another branch
  (`test/sqlite-lock-race`) that another session is using. It was not switched, edited or run.
- Stage 9 is not an installable package (`[tool.uv] package = false`). Stage 11 will use a **separate clone pinned at
  `97f6b1f`** inside this folder (`vendor/stage9/`, git-ignored), and check its files against Stage 9's own
  `benchmarks/configs/freeze.yaml` hashes before any run.

## Naming: two sets of arm letters

Stage 9 has arms A (legacy), B (conventional rules) and C (rules + AI). Stage 11 has arms A (hosted API), B
(rules + cache, API for the rest) and C (self-hosted model). To avoid mix-ups, **Stage 9's arms are always written
S9-A, S9-B, S9-C** in this repo. Stage 11's arm A *is* S9-C, served as it is today.

## What "the draft step" is in Stage 9

S9-C is not one model call. It is a **tool-use loop** (`app/ai/loop.py`):

1. S9-B's rules engine runs first. Its action is final; the model can't change it (`app/ai/validation.py`).
2. Code builds the context: redacted member messages, the engine's result, labelled as data (`app/ai/context.py`).
3. The model calls up to five read-only tools (member, stays, ledger, policy search, eligibility) and ends by calling
   `submit_recommendation` with a `Proposal`: summary, facts, action, citations, explanation and **`draft_reply`**
   (`app/ai/tools.py`).
4. Code validates the proposal: action equals the engine's, citations were really retrieved, no invented stay, amount,
   percentage or promise. One repair is allowed; after that S9-B's result stands (the fallback).
5. Limits: 6 turns, 60 s deadline, 30 s per call, 2 provider failures, 2,000 output tokens (`config/ai/hg-demo.yaml`).
6. A person approves any credit. Approval is bound to the exact action by an HMAC (`app/domain/approval_binding.py`).
   The AI step has no business effects.

So a **validated draft** = a `Proposal` that passes `problems_with()`. "Draft-ready time" has to run from the start of
the investigation to that moment, across every turn and tool call.

## What the stored results already show (observations, not targets)

| Observation | Value | Source |
|---|---|---|
| S9-C cost per case, held-out, live Claude Haiku 5.5 | $0.00169 to $0.00171 (3 runs × 80 cases) | `benchmarks/reports/heldout/comparison.md` |
| S9-C "worst investigation per case", p50 / p95 | 7.75 s / 11.58 s (240 case-runs, concurrency 1) | `benchmarks/results/live/c-heldout-r{1,2,3}/results.jsonl` |
| Stage 9's own registered latency limit (H5) | p95 ≤ 15 s | `benchmarks/benchmark-thresholds.yaml` |
| Model turns per case | 3.7 (896 turns over 240 case-runs) | `benchmarks/results/live/spend-ledger.jsonl` |
| Input tokens per turn, p50 / p95 / max | 2,462 / 3,071 / 5,307 | same ledger, held-out runs r1-r3 |
| Output tokens per turn, p50 / p95 / max | 141 / 1,143 / 1,881 (the long one is the submit turn with the draft) | same |
| Cases that fell back to S9-B's result | 4 of 80 per run (9 conflicts + 3 invalid results over 3 runs) | results rows, `ai_stops` |
| Declared load (an assumption, not a measurement) | ~320 requests a month, ~15 per business day, ~45 a day at a 3× peak | `docs/load-profile.md` (assumption A1) |

Three things follow, stated now so nobody is surprised later:

1. **Arm A already misses the provisional 6 s target.** Its p95 is about 11.6 s at concurrency 1. The 6 s target is
   about twice as strict as Stage 9's own 15 s limit. That makes the target meaningful, not decorative.
2. **Draft-ready time is mostly "how many turns", then "how fast each turn".** About 3.7 sequential calls per case,
   and one long output turn. Arm B wins by skipping turns; arm C has to win per token. A faster server can't remove
   sequential turns.
3. **At the declared volume, self-hosting is very unlikely to win on cost.** 320 cases × $0.0017 ≈ **$0.54 a month**
   of model cost for arm A (estimate from the two stored numbers above). Any GPU billed by the hour costs more than
   that in its first hour. The useful outputs for arm C are therefore the **crossover volume**, latency under load,
   and what would make self-hosting worth it (data residency, scale, price changes). The evidence is allowed to say
   "stay on A or B".

## Reuse unchanged (imported from the pinned clone, never copied and edited)

| What | Where in Stage 9 | Why it's reused as is |
|---|---|---|
| The loop and its stop conditions | `app/ai/loop.py` | Same behaviour on every arm; only the provider changes |
| Validation of a proposal | `app/ai/validation.py` | This is what "validated" means in "validated draft-ready" |
| Context building and redaction | `app/ai/context.py`, `app/ai/redaction.py` | Same input to every arm; PII rules unchanged |
| Tools and the `Proposal` schema | `app/ai/tools.py` | Read-only, scoped to the case's member |
| Limits and the price type | `app/ai/config.py`, `config/ai/hg-demo.yaml` | Same limits for every arm unless a config says otherwise |
| The prompt | `config/prompts/arm_c_v1.md` | One prompt for all arms in the main comparison |
| The provider seam | `app/ports/model_provider.py` | Arm C plugs in here, without touching the loop |
| Hosted model adapter | `app/adapters/anthropic_model.py` | This is arm A "as is" |
| Offline models | `app/adapters/mock_model.py` | Tests and local runs with no key |
| Case runner and scoring | `evaluations/journey.py`, `scoring.py`, `compare.py`, `decide.py` (paired bootstrap) | The same case success, false approvals and false denials definitions |
| Datasets, labels, generator | `benchmarks/datasets/v1/`, `seed_data/generator/` | Frozen cases; the generator can write a fresh sealed split |
| Domain rules | `app/domain/eligibility.py`, `approval_binding.py`, `app/services/write_path.py` | Deterministic, shared by all arms, never credited to AI |

## Wrap (new code in Stage 11, around Stage 9's code)

| New piece | Wraps | Why |
|---|---|---|
| `TimedProvider` | any `ModelProvider` | Per-turn timing (start, first token, end) without editing Stage 9; like Stage 9's `TracedProvider` |
| Streaming variant of the Anthropic adapter | `anthropic_model.py` behaviour | TTFT and inter-token latency need streaming. Arm A "as is" stays non-streaming; streaming is labelled as a serving mode (M6b) |
| `OpenAICompatibleModel` | the `ModelProvider` port | One adapter for llama-server (local, CPU) and vLLM (GPU). Tool calls in the OpenAI format; parser support checked in official docs first |
| Arm B router, templates, cache | S9-B's signals (`app/arms/conventional/signals.py`), routing rules (`config/routing/thresholds.yaml`) | Routine intents skip the model; the rest go to arm A |
| Stage 11 spend ledger and guard | the pattern of `evaluations/spend.py` and `live_model.GuardedModel` | Its own ledger and caps ($10 API, $40 GPU, $60 total); GPU billed per second, not per token |
| Gateway | the arms | Auth, rate limit, bounded queue, deadlines, cancellation, traces, fallback (M4) |
| Freeze check | `benchmarks/configs/freeze.yaml` | Proves the clone is the code Stage 9 measured |

## Must not be touched

- The Stage 9 checkout, its branch, its `.env`, its database and its Docker stack.
- Stage 9's spend ledger (`benchmarks/results/live/spend-ledger.jsonl`) and its $5 cap. Stage 11 has its own.
- Stage 9's results, reports, labels, thresholds, freeze file and prompt. Stage 11 writes only to its own `results/`.
- The deterministic write path: eligibility, approvals, idempotency, reconciliation, kill switch. No arm changes them.
- Stage 9's Cloud Run demo project and budgets.

## Gaps found while reading (M0 audits each one)

1. **Two latency definitions in one table.** For S9-C, `latency_s` is the longest AI run in the case (server side,
   `perf_counter`). For S9-A and S9-B it is the whole scripted case. The "Script time p50 / p95" row compares the two.
2. **No TTFT, no inter-token latency, no per-turn timing on disk.** Calls are non-streaming. Per-step timings
   (`AiStep.elapsed_ms`) live in a disposable SQLite file per run and are gone. The ledger's timestamps are to the second.
3. **No peaks.** Every benchmark ran at concurrency 1. The load test (`performance/reports/2026-11-14-local.md`) used
   the mock model, so it says nothing about model queueing.
4. **Draft wording is never scored.** Quality in Stage 9 means the right action, ledger and outcome. The reply text is
   checked only for invented numbers, promises and percentages. A "correct draft" needs a definition here.
5. **Held-out labels are public** since 2026-11-13. A new held-out claim needs a split written after that date.
6. **H5's wording** says "p95 … over 234 correct cases", but the p95 is computed over all 240 case-runs; 234 is the
   cost denominator. To be confirmed in M0.
7. **Percentile method:** `latency_p95` takes index `int(0.95 × n)`, slightly higher than nearest-rank. Conservative,
   but Stage 11 should use one stated method everywhere.
8. Each arm has a `*-heldout-lost` run. What "lost" means is to be read in M0, not guessed.

## Proposed layout

```
stage11-draft-serving/
  gateway/                 M4: auth, rate limit, bounded queue (429/503 + Retry-After), deadlines,
                           cancellation, traces, fallback to the rules result
  arms/
    a_api/                 Stage 9's loop + Anthropic adapter as is (= S9-C); streaming variant labelled
    b_rules/               router, approved templates, response cache, fall-through to a_api
    c_selfhost/            OpenAI-compatible adapter; config1.yaml (defaults), config2.yaml (tuned)
  bench/                   load generator, GuideLLM and `vllm bench serve` wrappers, timing collectors,
                           shadow and reconciliation tools
  eval/                    frozen case-set pointer + hashes, scoring reuse, draft checks, gates
  deploy/
    local/                 llama-server on CPU (behaviour only, never capacity numbers), 127.0.0.1
    cloudrun_gpu/          L4 service: up, down, teardown, cost estimate
    runpod/                pod: up, down, teardown, cost estimate
  results/<run-id>/        manifest.json, raw events.jsonl, summary.md; written once, never edited
  scripts/                 preflight, ci_local.ps1, spend guard, profile of Stage 9's results
  tests/
  docs/                    brief, metrics audit, root causes, plan, decisions, verification log, spend, runbook
  vendor/stage9/           git-ignored clone pinned at 97f6b1f, checked against freeze.yaml
  targets.yaml             DRAFT until approved
```

Root files follow the portfolio standard (README, LICENSE, SECURITY, CHANGELOG, pyproject, `.env.example`,
pre-commit with gitleaks, CI). They are added when code arrives, not in this planning step.
