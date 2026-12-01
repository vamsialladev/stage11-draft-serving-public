# Stage 11 plan: Support Draft Serving — self-host or API?

> Simulated engagement, synthetic data. DRAFT for the owner's review, 2026-11-23. Nothing here has run. Costs are
> estimates with their sources; prices come from web search results on 2026-11-23 and **must be re-read on the
> official pages before each approval**.

## Approval checklist (yes / no)

| # | Decision | Yes / No |
|---|---|---|
| 1 | Approve `targets.yaml` as written (it stays provisional; changes after M2 are logged as new experiments) | |
| 2 | Seal a fresh split (M1.5) as described below: 100 decision cases + 30 stress cases, seed [private seed], before any Stage 11 arm runs. **Done 2026-11-25 as 80 + 30**, the generator's registered quotas (D-002) | yes |
| 3 | Milestone order and acceptance criteria below | |
| 4 | GPU provider: **RunPod for benchmarks, Cloud Run GPU only for one cold-start test** (section "GPU provider") | |
| 5 | Free downloads needed before M2 (Python packages via `uv`, llama.cpp Windows build, one small GGUF model): approve each one when I ask, with file name and size | |
| 6 | `git init` here with a first commit on `main`, local only (no remote, no push) | |
| 7 | Spend envelope per milestone (table below). Every paid step still needs its own "go" | |

**The owner approved the checklist on 2026-11-25** ("Approve, start M1.5"). Row 5 still means one approval per
download; M1.5 needed none (D-003).

## Spend envelope (estimates; the caps are yours)

| Milestone | API est. | GPU est. | Basis |
|---|---|---|---|
| M2 measure arm A | $1.70 | $0 | 300 sealed case-runs + 90 stress + 90 burst + 150 group + ≤300 sweep, at $0.0017–0.0021 per case (Stage 9 observed) |
| M5 arm B | $0.60 | $0 | API only for the non-routine share, 3 runs + burst |
| M6 arm C | $0 | $12 | ~10 h RunPod L4 at ~$0.69/h + storage ~$1; ~3 h Cloud Run L4 at ~$1.0–1.4/h all-in |
| M6b serving modes | $1.50 | $1.50 | sync / streaming / async / batch on arm A; one GPU session for C |
| M7 shadow, canary, rollback | $0.60 | $3 | shadow replay + drills |
| M9 re-measure | $0.70 | $2.10 | A once + the chosen arm 3 times, through the gateway |
| **Total** | **≈ $5.10** of $10 | **≈ $18.60** of $40 | **≈ $24** of $60 |

**80% warnings:** API $8, GPU $32, total $48. Every live call checks a Stage 11 ledger
(`results/spend-ledger.jsonl`, append-only) against the most that call could cost, the same pattern as Stage 9's
`evaluations/spend.py`. The provider's own limits are the stop that holds if my code is wrong: an Anthropic Console
spend limit for the API key, a prepaid RunPod balance with auto-recharge off, and a Cloud Run spend-cap budget.

## GPU provider (decided here, both costed)

| | RunPod (L4, Secure Cloud) | Cloud Run GPU (L4) |
|---|---|---|
| Price (search result, 2026-11-23) | ~$0.69/h per GPU, per-second billing ([L4 page](https://www.runpod.io/gpu-models/l4)) | $0.0001867/s non-zonal ≈ $0.67/h, GPU only; CPU and memory extra; instance-based billing required ([pricing](https://cloud.google.com/run/pricing)) |
| Hard stop | Prepaid balance, auto-recharge off | Spend-cap budget (Stage 9 confirmed Cloud Run is covered; enforcement "isn't instant") |
| What it's good for | Long bench sessions, vLLM image of our choice, `vllm bench serve` and GuideLLM on the box | Scale-to-zero and **cold start**, which decides whether self-hosting can ever be cheap at low volume |
| Teardown (syntax re-checked in official docs before use) | `runpodctl remove pod <POD_ID>`; delete any network volume in the console; proof: `runpodctl get pod` lists none, balance stops falling | `gcloud run services delete <SERVICE> --region <REGION> --quiet`; delete the image in Artifact Registry; proof: `gcloud run services list` is empty |
| Account | Yours; you add credit and create the API key in their console | A **new** Google Cloud project for Stage 11, never Stage 9's demo project; GPU quota may need a request |

**Decision:** RunPod for all capacity and quality runs; Cloud Run GPU for one cold-start and scale-to-zero test.
Cloud Run only if budget is left after M6's RunPod work.

## Milestones

Each milestone ends with: tests, lint and gitleaks run locally; `docs/verification-log.md` and `docs/spend.md`
updated; a decision record for anything chosen; a 3-line note to you.

### M1.5: seal the comparison split (before M2)
- **Built:** `vendor/stage9/` clone pinned at `97f6b1f`, checked against Stage 9's `freeze.yaml`; a Stage 11 wrapper
  around Stage 9's generator (no edits to Stage 9 code); `eval/sealed/` with 80 held-out cases + 30 stress cases
  (S01–S05; S03 is the cross-member case), the generator's registered quotas (D-002); SHA-256 of cases and labels in
  `eval/sealed/manifest.json`; `eval/wording_sample.json` (30 case IDs per arm, seeded, stratified).
- **Tuning data:** Stage 9's dev and validation splits only. No arm is tuned on the sealed split.
- **Acceptance:** the hashes are committed before any arm code that could run on them; a test fails if a sealed
  file changes; composition matches the declared proportions.
- **Stop if:** the generator can't write a new split without changing Stage 9 code (then I report options).
- **Limit stated:** the generator reuses Stage 9's phrase bank, so wording is not new to the system.
- **Hours:** 3. **Cost:** $0.

### M2: measure arm A (paid API)
- **Status (2026-11-26):** offline build done and tested on mock; every arm runs through Stage 9's app path with the
  breaker on (D-005), load workers are processes (D-006). The paid runs wait for the owner's go:
  `docs/m2-paid-run-plan.md` (≈ $1.26 estimate, 636 requests, about 3 hours).
- **Built:** `arms/a_api/` (Stage 9's loop + Anthropic adapter, unchanged); `TimedProvider` (per-turn start and
  end; no content); `bench/driver.py` (Poisson arrivals, profiles from `targets.yaml`, writes `events.jsonl`);
  the Stage 11 spend guard; preflight profile `api-live` (prints set / missing only).
- **Measured:** VDR p50 / p95 / p99, per-turn E2E, turns per draft, draft rate, case success, false approvals,
  cross-member leaks, cost per correct draft. At base (sequential), burst 10× and the group profile; the capacity
  sweep stops at the first provider 429.
- **Acceptance:** a mock run of the whole pipeline passes first; the live run's three cost records agree; every
  number in the report links to `results/<run-id>/`.
- **Stop if:** spend passes the M2 envelope; a hard guardrail breaks; a measurement bug appears after the first
  live run (stop and note, no fix).
- **Hours:** 8. **Cost:** ~$1.70 API. **Needs:** your "go" and the API key set in `.env` by you.

### M4: local gateway
- **Built:** `gateway/` (FastAPI): auth token, per-caller rate limit, bounded queue that answers 429 (rate) or 503
  (queue full) with `Retry-After`, a deadline per request (60 s, as Stage 9), cancellation that reaches the loop
  (Stage 9's `cancelled` hook), OpenTelemetry traces with no content, fallback to the rules result, kill switch.
  Binds to 127.0.0.1.
- **Measured (mock model and llama-server on CPU, behaviour only):** queue-full answers 503 in under 200 ms;
  `Retry-After` present on every 429 and 503; a cancelled request stops before its next model call; a timed-out
  request returns the rules result.
- **Acceptance:** a test per behaviour; overload test shows no 5xx other than the declared 503; gateway overhead
  measured (p95 added ms) so later numbers can be read with it.
- **Stop if:** cancellation can't reach the loop without editing Stage 9 code (then a decision record).
- **Hours:** 12. **Cost:** $0.

### M5: arm B (rules, templates, cache; API for the rest)
- **Built:** `arms/b_rules/`: a router using S9-B's signals and the engine's result to pick routine intents
  (chosen on dev/validation, rule committed before the sealed run); approved templates filled only with
  engine-given values (validated by the same `problems_with()`); an exact-match cache keyed by the evidence hash;
  everything else goes to arm A.
- **Measured:** share routed, VDR, draft rate, guardrails, cost per correct draft, false-routine rate (a case
  routed to a template that the label says needed the model).
- **Acceptance:** templates pass validation on every routed dev case; guardrails hold on the sealed split.
- **Stop if:** a template could state an amount or promise the engine didn't give.
- **Hours:** 8. **Cost:** ~$0.60 API.

### M6: arm C on GPU (config 1 default, config 2 tuned)
- **Built first, locally ($0):** `arms/c_selfhost/` `OpenAICompatibleModel` (tool calls in OpenAI format,
  streaming for TTFT and ITL); runs against llama-server on CPU with a small GGUF of the same model family
  (behaviour only, never capacity). Model chosen from official model cards: an open-weight instruct model with
  tool calling supported by vLLM's parser, fitting an L4 (24 GB). Recorded as a decision with the options.
- **Then on RunPod:** vLLM config 1 (defaults) and config 2 (tuned on dev/validation only: max sequences, max
  model length, prefix caching, quantization if needed). `vllm bench serve` and GuideLLM sweeps with the declared
  token mix; then the real loop on the sealed split, 3 runs per config.
- **Then on Cloud Run (if budget allows):** one cold-start test: time from zero instances to the first validated
  draft.
- **Measured:** TTFT, ITL, per-turn E2E, VDR at each profile, goodput per GPU-hour at the VDR target, tool-call
  parse failures, draft rate, guardrails, cost per correct draft including idle time, crossover volume.
- **Acceptance:** every GPU session has a start and teardown row in `docs/spend.md` with proof of teardown.
- **Stop if:** a pod or service is found running outside a session; GPU spend passes $32; tool-call failures make
  the draft rate fall below the guardrail on dev (then config 2 is the last try, and C is reported as is).
- **Hours:** 16. **Cost:** ~$12 GPU.

### M6b: serving modes for the same workload
- **Compared:** sync (today), streaming (progress and draft text shown as they arrive; VDR unchanged by
  definition), async queue + webhook (time to notify), nightly batch (provider batch pricing read from the official
  price page first).
- **Measured:** VDR, time to first visible progress, time to notify, cost per correct draft, and what each mode
  needs from the agent's workflow.
- **Acceptance:** one table, same cases, same definitions; perceived-wait gains never reported as VDR gains.
- **Hours:** 8. **Cost:** ~$1.50 API, ~$1.50 GPU.

### M7: shadow, reconciliation, canary, degraded v2, rollback
- **Built:** shadow mode in the gateway (the candidate runs on a copy of each request; its output never reaches a
  case), a reconciliation report (candidate vs arm A, case by case, on decision fields), canary routing by
  percentage with an automatic stop on guardrail breach, a deliberately **degraded v2** (for example, half the
  context) to prove the canary catches it, and a rollback drill.
- **Measured:** disagreements found by reconciliation, time from breach to automatic stop, time to roll back,
  requests affected.
- **Acceptance:** degraded v2 is stopped by the canary before it passes its percentage; rollback restores arm A in
  under 5 minutes in the drill, measured.
- **Hours:** 10. **Cost:** ~$0.60 API, ~$3 GPU.

### M8: run it
- **Built:** `docs/runbook.md` (alerts, owners by role, actions), alert rules on VDR p95, draft rate, 5xx and spend,
  `deploy/*/teardown.ps1` with a check that nothing is left, and an owners table (simulated roles).
- **Acceptance:** a teardown run on each provider leaves nothing billable (listed and proved).
- **Hours:** 5. **Cost:** $0.

### M9: re-measure and decide
- **Measured:** arm A once and the chosen arm 3 times, through the gateway, with the same definitions and sealed
  split; a table of what improved and **what didn't**.
- **Built:** `docs/decision-memo.md` (5-minute read: the recommendation, the numbers with links, cost at base and
  group scale, the crossover, risks, and what evidence would reverse it).
- **Hours:** 6. **Cost:** ~$0.70 API, ~$2.10 GPU.

**Total estimate:** about 76 hours, about $24 of the $60 cap.

## Rules that hold in every milestone

- No paid call, GPU, cloud resource, push or publication without your "go", with the estimate and teardown shown.
- Secrets only in `.env` (git-ignored) or the provider's secret store; checked with preflight that prints set /
  missing only. I never read `.env`.
- Stage 9 stays read-only; Stage 11 uses the pinned clone.
- Results are written once to `results/<run-id>/`; a re-run gets a new ID.
- Mock and live results in different folders, labelled in every report; local CPU numbers are never capacity
  numbers.
- A measurement bug found after the sealed split is first run: stop and leave you a note.
