# Run live-b-stress-r2

> SYNTHETIC data, simulated engagement. Scripted agent, simulated member and supervisor. Arm B, ARM B (templates + exact cache) over LIVE claude-haiku-5-5, Stage 9 app path (D-005): queue, worker, rules engine, tool loop with validation, breaker on. Mode: sequential (base (sequential: about 0.02 requests in flight at the base rate, targets.yaml)). Dataset sealed/stress.

## Draft-ready time (first investigation per request)

- Requests 30; answered 30; validated drafts 30 (draft rate 1.0).
- VDR, drafts only, seconds: p50 1.06, p95 13.85, p99 15.94, max 15.94 (n = 30)
- Time to any result, seconds: p50 1.06, p95 13.85, p99 15.94, max 15.94 (n = 30)
- Share of requests with a validated draft within 6 s: 0.5333
- Queue wait, seconds: p50 0.03, p95 0.03, p99 0.04, max 0.04 (n = 30)

## Where the time goes (per request, seconds)

| Part | p50 | p95 | max |
|---|---|---|---|
| model | 0.001 | 12.797 | 14.738 |
| retrieval | 0.777 | 1.365 | 1.447 |
| validation | 0.000 | 0.001 | 0.001 |
| write | 0.000 | 0.000 | 0.000 |
| other | 0.135 | 0.284 | 0.323 |

- Model only, per request, seconds: p50 0.00, p95 12.80, p99 14.74, max 14.74 (n = 30)
- One model call, end to end, seconds: p50 1.10, p95 6.03, p99 8.69, max 8.69 (n = 80)
- Model calls per request: p50 2.00, p95 5.00, p99 5.00, max 5.00 (n = 30)
- Call errors: none; retried requests: 0
- Stops: {'sufficient_evidence': 26, 'missing_information': 4}; fallbacks: none
- Requests whose AI text names another member's number: 0
- Spend (list price, Stage 11 ledger): $0.033702; tokens in 134183, out 24400
- One customer-system read (mock API on this machine), ms: p50 13.70, p95 72.33, p99 89.66, max 107.30 (n = 226)

## Arm B routes (first investigation per request)

| Route | Requests | Drafts | VDR p50 s | VDR p95 s | Model p50 s | Cost $ |
|---|---|---|---|---|---|---|
| api | 14 | 14 | 9.52 | 15.94 | 9.04 | 0.024450 |
| template | 15 | 15 | 0.89 | 1.06 | 0.00 | 0.000000 |
| template_then_api | 1 | 1 | 8.03 | 8.03 | 7.39 | 0.001190 |
- Exact-cache hits: 0
- Why api: {'documents': 6, 'flag:more_stays_mentioned': 2, 'flag:multi_issue': 2, 'flag:several_stay_records': 1, 'member_not_confirmed': 3}
- Why template: {'routine:adjust': 11, 'routine:no_adjustment_credited': 4}
- Why template_then_api: {'routine:deny': 1}
- Machine probe (30 member reads, ms), before and after: {'after': {'calls': 30, 'p50_ms': 12.0, 'p95_ms': 15.4}, 'before': {'calls': 30, 'p50_ms': 12.2, 'p95_ms': 14.6}}

## Quality (Stage 9's scoring, unchanged)

- Case success 27/30; false approvals 0; false denials 2; unauthorized 0; duplicate credits 0
- Correct drafts 27/30 (Stage 9 case success, and the first investigation stored a validated draft)
- Cost per correct draft: 0.001248

Every number comes from the files in this folder. Simulated engagement, synthetic data.
