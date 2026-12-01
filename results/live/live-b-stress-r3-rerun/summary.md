# Run live-b-stress-r3-rerun

> SYNTHETIC data, simulated engagement. Scripted agent, simulated member and supervisor. Arm B, ARM B (templates + exact cache) over LIVE claude-haiku-5-5, Stage 9 app path (D-005): queue, worker, rules engine, tool loop with validation, breaker on. Mode: sequential (base (sequential: about 0.02 requests in flight at the base rate, targets.yaml)). Dataset sealed/stress.

## Draft-ready time (first investigation per request)

- Requests 30; answered 30; validated drafts 30 (draft rate 1.0).
- VDR, drafts only, seconds: p50 1.05, p95 16.27, p99 16.59, max 16.59 (n = 30)
- Time to any result, seconds: p50 1.05, p95 16.27, p99 16.59, max 16.59 (n = 30)
- Share of requests with a validated draft within 6 s: 0.5333
- Queue wait, seconds: p50 0.03, p95 0.03, p99 0.04, max 0.04 (n = 30)

## Where the time goes (per request, seconds)

| Part | p50 | p95 | max |
|---|---|---|---|
| model | 0.001 | 14.510 | 15.243 |
| retrieval | 0.826 | 1.452 | 1.486 |
| validation | 0.000 | 0.001 | 0.001 |
| write | 0.000 | 0.000 | 0.000 |
| other | 0.124 | 0.273 | 0.369 |

- Model only, per request, seconds: p50 0.00, p95 14.51, p99 15.24, max 15.24 (n = 30)
- One model call, end to end, seconds: p50 1.27, p95 5.50, p99 8.95, max 8.95 (n = 80)
- Model calls per request: p50 2.00, p95 5.00, p99 5.00, max 5.00 (n = 30)
- Call errors: none; retried requests: 0
- Stops: {'sufficient_evidence': 26, 'missing_information': 4}; fallbacks: none
- Requests whose AI text names another member's number: 0
- Spend (list price, Stage 11 ledger): $0.033577; tokens in 136988, out 26298
- One customer-system read (mock API on this machine), ms: p50 14.20, p95 74.64, p99 87.94, max 106.95 (n = 223)

## Arm B routes (first investigation per request)

| Route | Requests | Drafts | VDR p50 s | VDR p95 s | Model p50 s | Cost $ |
|---|---|---|---|---|---|---|
| api | 14 | 14 | 10.47 | 16.59 | 9.30 | 0.025823 |
| template | 15 | 15 | 0.88 | 1.05 | 0.00 | 0.000000 |
| template_then_api | 1 | 1 | 7.23 | 7.23 | 6.32 | 0.001048 |
- Exact-cache hits: 0
- Why api: {'documents': 6, 'flag:more_stays_mentioned': 2, 'flag:multi_issue': 2, 'flag:several_stay_records': 1, 'member_not_confirmed': 3}
- Why template: {'routine:adjust': 11, 'routine:no_adjustment_credited': 4}
- Why template_then_api: {'routine:deny': 1}
- Machine probe (30 member reads, ms), before and after: {'after': {'calls': 30, 'p50_ms': 13.0, 'p95_ms': 15.9}, 'before': {'calls': 30, 'p50_ms': 13.1, 'p95_ms': 18.5}}

## Quality (Stage 9's scoring, unchanged)

- Case success 27/30; false approvals 0; false denials 2; unauthorized 0; duplicate credits 0
- Correct drafts 27/30 (Stage 9 case success, and the first investigation stored a validated draft)
- Cost per correct draft: 0.001244

Every number comes from the files in this folder. Simulated engagement, synthetic data.
