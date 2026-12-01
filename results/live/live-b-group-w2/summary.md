# Run live-b-group-w2

> SYNTHETIC data, simulated engagement. Scripted agent, simulated member and supervisor. Arm B, ARM B (templates + exact cache) over LIVE claude-haiku-5-5, Stage 9 app path (D-005): queue, worker, rules engine, tool loop with validation, breaker on. Mode: load (group_100_properties). Dataset sealed/heldout.

## Draft-ready time (first investigation per request)

- Requests 134; answered 134; validated drafts 126 (draft rate 0.9403).
- VDR, drafts only, seconds: p50 1.40, p95 12.30, p99 15.43, max 17.51 (n = 126)
- Time to any result, seconds: p50 1.43, p95 12.33, p99 16.83, max 17.51 (n = 134)
- Share of requests with a validated draft within 6 s: 0.7388
- Queue wait, seconds: p50 0.05, p95 0.10, p99 0.94, max 1.90 (n = 134)

## Where the time goes (per request, seconds)

| Part | p50 | p95 | max |
|---|---|---|---|
| model | 0.001 | 10.818 | 15.881 |
| retrieval | 1.179 | 2.041 | 4.014 |
| validation | 0.000 | 0.001 | 0.002 |
| write | 0.000 | 0.000 | 0.000 |
| other | 0.156 | 0.296 | 0.470 |

- Model only, per request, seconds: p50 0.00, p95 10.82, p99 13.87, max 15.88 (n = 134)
- One model call, end to end, seconds: p50 0.00, p95 5.79, p99 6.62, max 7.74 (n = 317)
- Model calls per request: p50 2.00, p95 4.00, p99 4.00, max 5.00 (n = 134)
- Call errors: none; retried requests: 2
- Stops: {'sufficient_evidence': 122, 'missing_information': 4, 'unresolvable_conflict': 6, 'none': 2}; fallbacks: {'unresolvable_conflict': 6}
- Requests whose AI text names another member's number: 0
- Spend (list price, Stage 11 ledger): $0.049215; tokens in 259732, out 46397
- One customer-system read (mock API on this machine), ms: p50 19.05, p95 104.99, p99 127.28, max 186.22 (n = 829)

## Arm B routes (first investigation per request)

| Route | Requests | Drafts | VDR p50 s | VDR p95 s | Model p50 s | Cost $ |
|---|---|---|---|---|---|---|
| api | 38 | 30 | 10.68 | 15.43 | 8.68 | 0.042357 |
| template | 90 | 90 | 1.37 | 1.64 | 0.00 | 0.000000 |
| template_then_api | 6 | 6 | 9.19 | 13.17 | 7.54 | 0.006858 |
- Exact-cache hits: 29
- Why api: {'action:request_info': 2, 'documents': 6, 'flag:attachment_not_read': 4, 'flag:more_stays_mentioned': 4, 'flag:multi_issue': 6, 'flag:non_english': 4, 'flag:several_stay_records': 6, 'no_single_stay': 6}
- Why template: {'routine:adjust': 55, 'routine:deny': 4, 'routine:no_adjustment_credited': 13, 'routine:no_adjustment_pending': 6, 'routine:not_checked_out': 3, 'routine:wait_until': 9}
- Why template_then_api: {'routine:deny': 2, 'routine:escalate': 4}
- Machine probe (30 member reads, ms), before and after: {'after': {'calls': 30, 'p50_ms': 6.8, 'p95_ms': 12.4}, 'before': {'calls': 30, 'p50_ms': 17.4, 'p95_ms': 21.0}}
- Case intake before the investigation (harness), seconds: p50 0.02, p95 0.04, p99 0.06, max 0.06 (n = 134)

Every number comes from the files in this folder. Simulated engagement, synthetic data.
