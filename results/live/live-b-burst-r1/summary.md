# Run live-b-burst-r1

> SYNTHETIC data, simulated engagement. Scripted agent, simulated member and supervisor. Arm B, ARM B (templates + exact cache) over LIVE claude-haiku-5-5, Stage 9 app path (D-005): queue, worker, rules engine, tool loop with validation, breaker on. Mode: load (burst_10x_base). Dataset sealed/heldout.

## Draft-ready time (first investigation per request)

- Requests 32; answered 32; validated drafts 32 (draft rate 1.0).
- VDR, drafts only, seconds: p50 0.97, p95 11.31, p99 14.08, max 14.08 (n = 32)
- Time to any result, seconds: p50 0.97, p95 11.31, p99 14.08, max 14.08 (n = 32)
- Share of requests with a validated draft within 6 s: 0.75
- Queue wait, seconds: p50 0.05, p95 2.31, p99 9.69, max 9.69 (n = 32)

## Where the time goes (per request, seconds)

| Part | p50 | p95 | max |
|---|---|---|---|
| model | 0.001 | 9.848 | 13.263 |
| retrieval | 0.775 | 1.167 | 1.184 |
| validation | 0.000 | 0.001 | 0.001 |
| write | 0.000 | 0.000 | 0.000 |
| other | 0.123 | 0.249 | 0.255 |

- Model only, per request, seconds: p50 0.00, p95 9.85, p99 13.26, max 13.26 (n = 32)
- One model call, end to end, seconds: p50 0.00, p95 6.17, p99 8.91, max 8.91 (n = 74)
- Model calls per request: p50 2.00, p95 4.00, p99 5.00, max 5.00 (n = 32)
- Call errors: none; retried requests: 0
- Stops: {'sufficient_evidence': 32}; fallbacks: none
- Requests whose AI text names another member's number: 0
- Spend (list price, Stage 11 ledger): $0.010764; tokens in 57513, out 10007
- One customer-system read (mock API on this machine), ms: p50 13.60, p95 66.64, p99 72.59, max 75.27 (n = 194)

## Arm B routes (first investigation per request)

| Route | Requests | Drafts | VDR p50 s | VDR p95 s | Model p50 s | Cost $ |
|---|---|---|---|---|---|---|
| api | 6 | 6 | 9.80 | 11.31 | 8.73 | 0.009196 |
| template | 25 | 25 | 0.95 | 3.21 | 0.00 | 0.000000 |
| template_then_api | 1 | 1 | 14.08 | 14.08 | 13.26 | 0.001568 |
- Exact-cache hits: 0
- Why api: {'documents': 2, 'flag:attachment_not_read': 1, 'flag:multi_issue': 1, 'flag:non_english': 1, 'no_single_stay': 1}
- Why template: {'routine:adjust': 14, 'routine:deny': 4, 'routine:no_adjustment_credited': 3, 'routine:no_adjustment_pending': 1, 'routine:wait_until': 3}
- Why template_then_api: {'routine:escalate': 1}
- Machine probe (30 member reads, ms), before and after: {'after': {'calls': 30, 'p50_ms': 12.8, 'p95_ms': 14.3}, 'before': {'calls': 30, 'p50_ms': 12.3, 'p95_ms': 16.8}}
- Case intake before the investigation (harness), seconds: p50 0.02, p95 0.03, p99 0.03, max 0.03 (n = 32)

Every number comes from the files in this folder. Simulated engagement, synthetic data.
