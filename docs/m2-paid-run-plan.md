# M2 paid run plan: measure arm A (needs the owner's go)

> Simulated engagement, synthetic data. Written 2026-11-26, after the offline build. **Nothing here has run live.**
> Costs are estimates from Stage 9's stored per-case cost (Claude Haiku 5.5 at list price, checked 2026-11-06 in
> Stage 9's `config/ai/hg-demo.yaml`): mean $0.0017, max $0.0041 per case
> (`results/s9-profile-2026-11-23/profile.json`). No cloud, no GPU, nothing to tear down: arm A is API calls only.

## What runs, in order, and what it costs

Every command runs from `C:\projects\project1\stage11-draft-serving` with Stage 9's locked Python
(`vendor\stage9\.venv\Scripts\python.exe`). Every run has its own **run limit** (a hard stop inside the code, checked
before each call against the worst case, 30,000 input + 2,000 output tokens = $0.032). The run limits add up to more
than the estimate on purpose, so a slow case doesn't cut a run short. An interrupted run is never extrapolated.

| # | Run ID | What | Requests | Estimate | Run limit | Wall time |
|---|---|---|---|---|---|---|
| 1 | `live-a-smoke-1` | Smoke: 2 Stage 9 dev cases, sequential | 2 | $0.004 | $0.05 | ~1 min |
| 2 | `live-a-heldout-r1`, `-r2`, `-r3` | Quality and base-rate VDR: sealed held-out, sequential, 3 runs | 3 × 80 | $0.41 | $0.35 each | ~15 min each |
| 3 | `live-a-stress-r1`, `-r2`, `-r3` | Guardrails: sealed stress (injection, cross-member, tool spam), 3 runs | 3 × 30 | $0.19 | $0.15 each | ~6 min each |
| 4 | `live-a-burst-r1`, `-r2`, `-r3` | 10× base burst, 90 an hour for 20 min, 1 worker (as is) | 32 + 26 + 31 | $0.15 | $0.15 each | 20 min each |
| 5 | `live-a-group-w1`, `live-a-group-w2` | 100-property profile, 450 an hour for 20 min, 1 worker (as is), then 2 | 134 + 134 | $0.46 | $0.60 each | 20+ min each |
| 6 | `live-a-sweep-1` | Capacity: closed loop at 1, 2, 4 workers; stops at the first 429 or when harness-bound | ≤ 32 | $0.05 | $0.15 | ~10 min |
| | **Total** | | **≈ 636** | **≈ $1.26** | $3.35 if every limit were hit | **≈ 3 h** |

Stage 11's API cap is $10 (80% warning at $8). Spent so far: $0.00.

## Gates between steps

- **After 1 (smoke):** go on only if both cases complete, cost ≤ $0.01, no call errors, and the breakdown adds up.
  Otherwise stop and report.
- **Before 2:** arm A frozen (`python -m s11.freeze --arm a_api` says unchanged), Stage 9 pin check OK, clean tree.
  The driver refuses otherwise.
- **Any step:** a hard-guardrail breach (a false approval above arm A's own, a cross-member suspect, an unauthorized
  action, a duplicate credit) is reported straight away; it isn't a reason to change anything (arm A is the baseline).
- **Stop everything** if spend reaches $2.00 in this milestone (above the estimate, well inside the cap), if the
  provider returns repeated 5xx, or if the machine probe shows the laptop more than 2× slower than at the start.

## The exact commands (run by Claude after your go)

```powershell
vendor\stage9\.venv\Scripts\python.exe -m s11.preflight --profile api-live
vendor\stage9\.venv\Scripts\python.exe -m bench.driver sequential --runtime live --dataset s9v1 --split dev --cases DV-001,DV-002 --run-id live-a-smoke-1 --run-limit-usd 0.05 --confirm-paid
vendor\stage9\.venv\Scripts\python.exe -m s11.freeze --arm a_api
vendor\stage9\.venv\Scripts\python.exe -m bench.driver sequential --runtime live --dataset sealed --split heldout --run-number 1 --run-id live-a-heldout-r1 --run-limit-usd 0.35 --confirm-paid
vendor\stage9\.venv\Scripts\python.exe -m bench.driver sequential --runtime live --dataset sealed --split stress --run-number 1 --run-id live-a-stress-r1 --run-limit-usd 0.15 --confirm-paid
vendor\stage9\.venv\Scripts\python.exe -m bench.driver load --runtime live --dataset sealed --split heldout --profile burst_10x_base --repetition 1 --workers 1 --run-id live-a-burst-r1 --run-limit-usd 0.15 --confirm-paid
vendor\stage9\.venv\Scripts\python.exe -m bench.driver load --runtime live --dataset sealed --split heldout --profile group_100_properties --workers 1 --run-id live-a-group-w1 --run-limit-usd 0.60 --confirm-paid
vendor\stage9\.venv\Scripts\python.exe -m bench.driver sweep --runtime live --dataset sealed --split heldout --max-concurrency 4 --run-id live-a-sweep-1 --run-limit-usd 0.15 --confirm-paid
```

Runs 2 to 4 repeat with `--run-number 2 / 3` or `--repetition 2 / 3` and the matching run ID; run 5 repeats with
`--workers 2`. Each writes `results/live/<run-id>/` (manifest, attempts, requests or results, summary) and appends to
`results/spend-ledger.jsonl`.

## What it measures (definitions: docs/metrics-audit.md section 6, D-005)

- **VDR** (request to the draft stored after validation), p50 / p95 / p99 with n, at base (sequential), 10× burst and
  the 100-property profile; the share of requests with a validated draft within 6 s.
- **Breakdown per request:** model, retrieval, validation, other, queue; model-only latency on its own; per-call E2E.
- **Quality and guardrails** with Stage 9's scoring: case success, false approvals, false denials, unauthorized
  actions, duplicate credits, draft rate, cross-member suspects; cost per correct draft.
- **Capacity:** where VDR or 429s start, up to what this laptop can drive (the sweep stops when it's harness-bound).
- **Wording drafts** for the 30 sampled held-out cases, saved for your blind labels.

## What it can't tell us (stated in the report)

- Retrieval here is Stage 9's mock customer API on this laptop (about 1 s per request, mostly the member search), not
  the hotel group's real systems. It's reported apart, and the machine probe records the laptop's speed each run.
- One laptop can drive about 2 worker processes before it measures itself (M2 build, verification log). Higher
  concurrency is for the GPU box in M6, where the load generator runs on Linux with more cores.
- Time to first token and inter-token latency: arm A as is doesn't stream. Those come with M6b's streaming mode.

## Your steps to put the API key in `.env` (you do these; never paste the key into chat)

1. In the Anthropic Console, create a **new API key just for Stage 11**, in a workspace with a **monthly spend limit
   of $10** (the console's limit is the stop that holds even if Stage 11's code is wrong).
2. In PowerShell:

```powershell
cd C:\projects\project1\stage11-draft-serving
```

```powershell
Copy-Item .env.example .env
```

```powershell
notepad .env
```

3. In Notepad, paste the key after `ANTHROPIC_API_KEY=` (no quotes, no spaces). Leave the other lines as they are.
   Save and close.
4. Check it, without showing any value:

```powershell
vendor\stage9\.venv\Scripts\python.exe -m s11.preflight --profile api-live
```

   You should see `profile api-live: READY` and every line ending in `set`. `.env` is git-ignored; preflight also
   fails if it ever becomes tracked.
5. Tell me "go M2, up to $X" (the plan above estimates $1.26; I suggest approving up to $2.00).
