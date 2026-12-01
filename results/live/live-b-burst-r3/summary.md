# Run live-b-burst-r3

> SYNTHETIC data, simulated engagement. Scripted agent, simulated member and supervisor. Arm B, ARM B (templates + exact cache) over LIVE claude-haiku-5-5, Stage 9 app path (D-005): queue, worker, rules engine, tool loop with validation, breaker on. Mode: load (burst_10x_base). Dataset sealed/heldout.

## Draft-ready time (first investigation per request)

- Requests 31; answered 31; validated drafts 28 (draft rate 0.9032).
- VDR, drafts only, seconds: p50 1.35, p95 13.95, p99 16.48, max 16.48 (n = 28)
- Time to any result, seconds: p50 1.40, p95 14.44, p99 16.48, max 16.48 (n = 31)
- Share of requests with a validated draft within 6 s: 0.7097
- Queue wait, seconds: p50 0.05, p95 0.09, p99 3.72, max 3.72 (n = 31)

## Where the time goes (per request, seconds)

| Part | p50 | p95 | max |
|---|---|---|---|
| model | 0.001 | 11.148 | 11.565 |
| retrieval | 1.150 | 2.120 | 2.777 |
| validation | 0.000 | 0.001 | 0.001 |
| write | 0.000 | 0.000 | 0.000 |
| other | 0.148 | 0.424 | 0.433 |

- Model only, per request, seconds: p50 0.00, p95 11.15, p99 11.57, max 11.57 (n = 31)
- One model call, end to end, seconds: p50 0.00, p95 5.38, p99 7.61, max 7.61 (n = 72)
- Model calls per request: p50 2.00, p95 4.00, p99 5.00, max 5.00 (n = 31)
- Call errors: none; retried requests: 1
- Stops: {'sufficient_evidence': 28, 'unresolvable_conflict': 2, 'none': 1}; fallbacks: {'unresolvable_conflict': 2}
- Requests whose AI text names another member's number: 0
- Spend (list price, Stage 11 ledger): $0.012177; tokens in 68246, out 10683
- One customer-system read (mock API on this machine), ms: p50 18.50, p95 99.73, p99 111.86, max 122.70 (n = 194)

## Arm B routes (first investigation per request)

| Route | Requests | Drafts | VDR p50 s | VDR p95 s | Model p50 s | Cost $ |
|---|---|---|---|---|---|---|
| api | 8 | 5 | 12.89 | 16.48 | 7.76 | 0.010890 |
| template | 22 | 22 | 1.34 | 1.52 | 0.00 | 0.000000 |
| template_then_api | 1 | 1 | 9.33 | 9.33 | 8.05 | 0.001287 |
- Exact-cache hits: 0
- Why api: {'documents': 1, 'flag:more_stays_mentioned': 1, 'flag:multi_issue': 2, 'flag:non_english': 1, 'flag:several_stay_records': 2, 'no_single_stay': 1}
- Why template: {'routine:adjust': 13, 'routine:deny': 2, 'routine:no_adjustment_credited': 3, 'routine:not_checked_out': 1, 'routine:wait_until': 3}
- Why template_then_api: {'routine:escalate': 1}
- Machine probe (30 member reads, ms), before and after: {'after': {'calls': 30, 'p50_ms': 16.3, 'p95_ms': 18.1}, 'before': {'calls': 30, 'p50_ms': 16.7, 'p95_ms': 21.4}}
- Case intake before the investigation (harness), seconds: p50 0.02, p95 0.04, p99 0.04, max 0.04 (n = 31)

Every number comes from the files in this folder. Simulated engagement, synthetic data.
