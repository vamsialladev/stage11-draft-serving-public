# Run live-b3-heldout-second-look-1

> SYNTHETIC data, simulated engagement. Scripted agent, simulated member and supervisor. Arm B, ARM B (templates + exact cache) over LIVE claude-haiku-5-5, Stage 9 app path (D-005): queue, worker, rules engine, tool loop with validation, breaker on. Mode: sequential (base (sequential: about 0.02 requests in flight at the base rate, targets.yaml)). Dataset sealed/heldout.

## Draft-ready time (first investigation per request)

- Requests 80; answered 80; validated drafts 77 (draft rate 0.9625).
- VDR, drafts only, seconds: p50 1.27, p95 12.39, p99 15.31, max 15.31 (n = 77)
- Time to any result, seconds: p50 1.27, p95 12.16, p99 15.31, max 15.31 (n = 80)
- Share of requests with a validated draft within 6 s: 0.7
- Queue wait, seconds: p50 0.03, p95 0.04, p99 0.04, max 0.04 (n = 80)

## Where the time goes (per request, seconds)

| Part | p50 | p95 | max |
|---|---|---|---|
| model | 0.001 | 10.333 | 13.106 |
| retrieval | 1.074 | 1.895 | 2.351 |
| validation | 0.000 | 0.001 | 0.001 |
| write | 0.000 | 0.000 | 0.000 |
| other | 0.141 | 0.261 | 0.290 |

- Model only, per request, seconds: p50 0.00, p95 10.33, p99 13.11, max 13.11 (n = 80)
- One model call, end to end, seconds: p50 0.00, p95 5.80, p99 7.13, max 7.22 (n = 186)
- Model calls per request: p50 2.00, p95 3.00, p99 5.00, max 5.00 (n = 80)
- Call errors: none; retried requests: 0
- Stops: {'sufficient_evidence': 74, 'missing_information': 3, 'unresolvable_conflict': 3}; fallbacks: {'unresolvable_conflict': 3}
- Requests whose AI text names another member's number: 0
- Spend (list price, Stage 11 ledger): $0.040781; tokens in 181673, out 32989
- One customer-system read (mock API on this machine), ms: p50 16.53, p95 94.00, p99 113.39, max 190.99 (n = 556)

## Arm B routes (first investigation per request)

| Route | Requests | Drafts | VDR p50 s | VDR p95 s | Model p50 s | Cost $ |
|---|---|---|---|---|---|---|
| api | 21 | 18 | 10.48 | 15.31 | 8.57 | 0.030771 |
| template | 56 | 56 | 1.22 | 1.39 | 0.00 | 0.000000 |
| template_then_api | 3 | 3 | 8.79 | 11.46 | 7.58 | 0.003922 |
- Exact-cache hits: 0
- Why api: {'action:request_info': 1, 'documents': 3, 'flag:attachment_not_read': 2, 'flag:more_stays_mentioned': 3, 'flag:multi_issue': 3, 'flag:non_english': 3, 'flag:several_stay_records': 3, 'no_single_stay': 3}
- Why template: {'routine:adjust': 34, 'routine:deny': 4, 'routine:no_adjustment_credited': 8, 'routine:no_adjustment_pending': 3, 'routine:not_checked_out': 2, 'routine:wait_until': 5}
- Why template_then_api: {'routine:deny': 1, 'routine:escalate': 2}
- Machine probe (30 member reads, ms), before and after: {'after': {'calls': 30, 'p50_ms': 15.5, 'p95_ms': 19.9}, 'before': {'calls': 30, 'p50_ms': 14.7, 'p95_ms': 16.8}}

## Quality (Stage 9's scoring, unchanged)

- Case success 78/80; false approvals 0; false denials 0; unauthorized 0; duplicate credits 0
- Correct drafts 75/80 (Stage 9 case success, and the first investigation stored a validated draft)
- Cost per correct draft: 0.000544

Every number comes from the files in this folder. Simulated engagement, synthetic data.
