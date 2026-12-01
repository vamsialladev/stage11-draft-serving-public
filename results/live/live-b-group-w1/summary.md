# Run live-b-group-w1

> SYNTHETIC data, simulated engagement. Scripted agent, simulated member and supervisor. Arm B, ARM B (templates + exact cache) over LIVE claude-haiku-5-5, Stage 9 app path (D-005): queue, worker, rules engine, tool loop with validation, breaker on. Mode: load (group_100_properties). Dataset sealed/heldout.

## Draft-ready time (first investigation per request)

- Requests 134; answered 134; validated drafts 124 (draft rate 0.9254).
- VDR, drafts only, seconds: p50 1.50, p95 28.99, p99 34.42, max 41.43 (n = 124)
- Time to any result, seconds: p50 1.55, p95 30.35, p99 34.42, max 41.43 (n = 134)
- Share of requests with a validated draft within 6 s: 0.6716
- Queue wait, seconds: p50 0.06, p95 22.33, p99 29.54, max 33.07 (n = 134)

## Where the time goes (per request, seconds)

| Part | p50 | p95 | max |
|---|---|---|---|
| model | 0.001 | 9.914 | 11.832 |
| retrieval | 1.202 | 2.129 | 4.446 |
| validation | 0.000 | 0.001 | 0.001 |
| write | 0.000 | 0.000 | 0.000 |
| other | 0.155 | 0.289 | 0.440 |

- Model only, per request, seconds: p50 0.00, p95 9.91, p99 11.34, max 11.83 (n = 134)
- One model call, end to end, seconds: p50 0.00, p95 4.59, p99 6.83, max 7.87 (n = 315)
- Model calls per request: p50 2.00, p95 4.00, p99 4.00, max 4.00 (n = 134)
- Call errors: none; retried requests: 4
- Stops: {'sufficient_evidence': 120, 'missing_information': 4, 'unresolvable_conflict': 6, 'none': 4}; fallbacks: {'unresolvable_conflict': 6}
- Requests whose AI text names another member's number: 0
- Spend (list price, Stage 11 ledger): $0.033862; tokens in 179932, out 31676
- One customer-system read (mock API on this machine), ms: p50 18.95, p95 103.55, p99 128.11, max 371.89 (n = 835)

## Arm B routes (first investigation per request)

| Route | Requests | Drafts | VDR p50 s | VDR p95 s | Model p50 s | Cost $ |
|---|---|---|---|---|---|---|
| api | 38 | 28 | 8.69 | 32.75 | 3.23 | 0.030195 |
| template | 90 | 90 | 1.42 | 23.03 | 0.00 | 0.000000 |
| template_then_api | 6 | 6 | 4.19 | 41.43 | 0.00 | 0.003667 |
- Exact-cache hits: 58
- Why api: {'action:request_info': 2, 'documents': 6, 'flag:attachment_not_read': 4, 'flag:more_stays_mentioned': 4, 'flag:multi_issue': 6, 'flag:non_english': 4, 'flag:several_stay_records': 6, 'no_single_stay': 6}
- Why template: {'routine:adjust': 55, 'routine:deny': 4, 'routine:no_adjustment_credited': 13, 'routine:no_adjustment_pending': 6, 'routine:not_checked_out': 3, 'routine:wait_until': 9}
- Why template_then_api: {'routine:deny': 2, 'routine:escalate': 4}
- Machine probe (30 member reads, ms), before and after: {'after': {'calls': 30, 'p50_ms': 16.9, 'p95_ms': 18.8}, 'before': {'calls': 30, 'p50_ms': 16.7, 'p95_ms': 21.5}}
- Case intake before the investigation (harness), seconds: p50 0.02, p95 0.03, p99 0.04, max 0.04 (n = 134)

Every number comes from the files in this folder. Simulated engagement, synthetic data.
