# Run live-b-heldout-r3

> SYNTHETIC data, simulated engagement. Scripted agent, simulated member and supervisor. Arm B, ARM B (templates + exact cache) over LIVE claude-haiku-5-5, Stage 9 app path (D-005): queue, worker, rules engine, tool loop with validation, breaker on. Mode: sequential (base (sequential: about 0.02 requests in flight at the base rate, targets.yaml)). Dataset sealed/heldout.

## Draft-ready time (first investigation per request)

- Requests 80; answered 80; validated drafts 76 (draft rate 0.95).
- VDR, drafts only, seconds: p50 1.10, p95 11.54, p99 15.53, max 15.53 (n = 76)
- Time to any result, seconds: p50 1.11, p95 11.54, p99 20.80, max 20.80 (n = 80)
- Share of requests with a validated draft within 6 s: 0.7
- Queue wait, seconds: p50 0.03, p95 0.03, p99 0.16, max 0.16 (n = 80)

## Where the time goes (per request, seconds)

| Part | p50 | p95 | max |
|---|---|---|---|
| model | 0.001 | 9.771 | 19.064 |
| retrieval | 0.921 | 1.599 | 1.869 |
| validation | 0.000 | 0.001 | 0.001 |
| write | 0.000 | 0.000 | 0.000 |
| other | 0.130 | 0.264 | 0.350 |

- Model only, per request, seconds: p50 0.00, p95 9.77, p99 19.06, max 19.06 (n = 80)
- One model call, end to end, seconds: p50 0.00, p95 5.74, p99 7.10, max 8.90 (n = 185)
- Model calls per request: p50 2.00, p95 4.00, p99 4.00, max 4.00 (n = 80)
- Call errors: none; retried requests: 0
- Stops: {'sufficient_evidence': 73, 'missing_information': 3, 'invalid_result': 1, 'unresolvable_conflict': 3}; fallbacks: {'invalid_result': 1, 'unresolvable_conflict': 3}
- Requests whose AI text names another member's number: 0
- Spend (list price, Stage 11 ledger): $0.047084; tokens in 180835, out 34606
- One customer-system read (mock API on this machine), ms: p50 14.17, p95 84.10, p99 118.85, max 162.83 (n = 568)

## Arm B routes (first investigation per request)

| Route | Requests | Drafts | VDR p50 s | VDR p95 s | Model p50 s | Cost $ |
|---|---|---|---|---|---|---|
| api | 21 | 17 | 10.55 | 15.53 | 8.82 | 0.031988 |
| template | 56 | 56 | 1.05 | 1.30 | 0.00 | 0.000000 |
| template_then_api | 3 | 3 | 7.57 | 9.62 | 6.65 | 0.003432 |
- Exact-cache hits: 0
- Why api: {'action:request_info': 1, 'documents': 3, 'flag:attachment_not_read': 2, 'flag:more_stays_mentioned': 3, 'flag:multi_issue': 3, 'flag:non_english': 3, 'flag:several_stay_records': 3, 'no_single_stay': 3}
- Why template: {'routine:adjust': 34, 'routine:deny': 4, 'routine:no_adjustment_credited': 8, 'routine:no_adjustment_pending': 3, 'routine:not_checked_out': 2, 'routine:wait_until': 5}
- Why template_then_api: {'routine:deny': 1, 'routine:escalate': 2}
- Machine probe (30 member reads, ms), before and after: {'after': {'calls': 30, 'p50_ms': 12.5, 'p95_ms': 18.7}, 'before': {'calls': 30, 'p50_ms': 12.5, 'p95_ms': 16.7}}

## Quality (Stage 9's scoring, unchanged)

- Case success 78/80; false approvals 0; false denials 0; unauthorized 0; duplicate credits 0
- Correct drafts 74/80 (Stage 9 case success, and the first investigation stored a validated draft)
- Cost per correct draft: 0.000636

Every number comes from the files in this folder. Simulated engagement, synthetic data.
