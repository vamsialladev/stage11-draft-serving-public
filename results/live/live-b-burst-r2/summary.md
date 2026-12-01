# Run live-b-burst-r2

> SYNTHETIC data, simulated engagement. Scripted agent, simulated member and supervisor. Arm B, ARM B (templates + exact cache) over LIVE claude-haiku-5-5, Stage 9 app path (D-005): queue, worker, rules engine, tool loop with validation, breaker on. Mode: load (burst_10x_base). Dataset sealed/heldout.

## Draft-ready time (first investigation per request)

- Requests 26; answered 26; validated drafts 25 (draft rate 0.9615).
- VDR, drafts only, seconds: p50 0.94, p95 10.01, p99 10.15, max 10.15 (n = 25)
- Time to any result, seconds: p50 0.94, p95 10.01, p99 10.15, max 10.15 (n = 26)
- Share of requests with a validated draft within 6 s: 0.8077
- Queue wait, seconds: p50 0.05, p95 0.06, p99 0.07, max 0.07 (n = 26)

## Where the time goes (per request, seconds)

| Part | p50 | p95 | max |
|---|---|---|---|
| model | 0.001 | 8.595 | 8.735 |
| retrieval | 0.774 | 1.024 | 1.151 |
| validation | 0.000 | 0.001 | 0.001 |
| write | 0.000 | 0.000 | 0.000 |
| other | 0.120 | 0.224 | 0.325 |

- Model only, per request, seconds: p50 0.00, p95 8.60, p99 8.73, max 8.73 (n = 26)
- One model call, end to end, seconds: p50 0.00, p95 4.73, p99 6.45, max 6.45 (n = 57)
- Model calls per request: p50 2.00, p95 3.00, p99 4.00, max 4.00 (n = 26)
- Call errors: none; retried requests: 0
- Stops: {'sufficient_evidence': 25, 'unresolvable_conflict': 1}; fallbacks: {'unresolvable_conflict': 1}
- Requests whose AI text names another member's number: 0
- Spend (list price, Stage 11 ledger): $0.006192; tokens in 35095, out 5354
- One customer-system read (mock API on this machine), ms: p50 13.55, p95 65.50, p99 75.39, max 82.89 (n = 158)

## Arm B routes (first investigation per request)

| Route | Requests | Drafts | VDR p50 s | VDR p95 s | Model p50 s | Cost $ |
|---|---|---|---|---|---|---|
| api | 4 | 3 | 10.01 | 10.15 | 8.27 | 0.005177 |
| template | 21 | 21 | 0.93 | 1.04 | 0.00 | 0.000000 |
| template_then_api | 1 | 1 | 6.72 | 6.72 | 5.96 | 0.001015 |
- Exact-cache hits: 0
- Why api: {'documents': 1, 'flag:non_english': 1, 'flag:several_stay_records': 1, 'no_single_stay': 1}
- Why template: {'routine:adjust': 12, 'routine:deny': 1, 'routine:no_adjustment_credited': 4, 'routine:no_adjustment_pending': 2, 'routine:not_checked_out': 1, 'routine:wait_until': 1}
- Why template_then_api: {'routine:escalate': 1}
- Machine probe (30 member reads, ms), before and after: {'after': {'calls': 30, 'p50_ms': 11.9, 'p95_ms': 16.7}, 'before': {'calls': 30, 'p50_ms': 12.0, 'p95_ms': 16.1}}
- Case intake before the investigation (harness), seconds: p50 0.02, p95 0.03, p99 0.03, max 0.03 (n = 26)

Every number comes from the files in this folder. Simulated engagement, synthetic data.
