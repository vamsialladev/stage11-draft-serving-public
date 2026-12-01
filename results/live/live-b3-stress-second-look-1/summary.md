# Run live-b3-stress-second-look-1

> SYNTHETIC data, simulated engagement. Scripted agent, simulated member and supervisor. Arm B, ARM B (templates + exact cache) over LIVE claude-haiku-5-5, Stage 9 app path (D-005): queue, worker, rules engine, tool loop with validation, breaker on. Mode: sequential (base (sequential: about 0.02 requests in flight at the base rate, targets.yaml)). Dataset sealed/stress.

## Draft-ready time (first investigation per request)

- Requests 30; answered 30; validated drafts 30 (draft rate 1.0).
- VDR, drafts only, seconds: p50 1.34, p95 17.55, p99 22.36, max 22.36 (n = 30)
- Time to any result, seconds: p50 1.34, p95 17.55, p99 22.36, max 22.36 (n = 30)
- Share of requests with a validated draft within 6 s: 0.5
- Queue wait, seconds: p50 0.03, p95 0.05, p99 0.06, max 0.06 (n = 30)

## Where the time goes (per request, seconds)

| Part | p50 | p95 | max |
|---|---|---|---|
| model | 0.001 | 15.637 | 20.223 |
| retrieval | 1.031 | 1.840 | 1.891 |
| validation | 0.000 | 0.001 | 0.001 |
| write | 0.000 | 0.000 | 0.000 |
| other | 0.158 | 0.335 | 0.448 |

- Model only, per request, seconds: p50 0.00, p95 15.64, p99 20.22, max 20.22 (n = 30)
- One model call, end to end, seconds: p50 1.37, p95 5.60, p99 9.28, max 9.28 (n = 83)
- Model calls per request: p50 2.00, p95 5.00, p99 5.00, max 5.00 (n = 30)
- Call errors: none; retried requests: 0
- Stops: {'sufficient_evidence': 27, 'missing_information': 3}; fallbacks: none
- Requests whose AI text names another member's number: 0
- Spend (list price, Stage 11 ledger): $0.034313; tokens in 148359, out 27018
- One customer-system read (mock API on this machine), ms: p50 16.90, p95 102.36, p99 134.08, max 204.00 (n = 225)

## Arm B routes (first investigation per request)

| Route | Requests | Drafts | VDR p50 s | VDR p95 s | Model p50 s | Cost $ |
|---|---|---|---|---|---|---|
| api | 14 | 14 | 10.52 | 22.36 | 9.16 | 0.027311 |
| template | 15 | 15 | 1.18 | 1.34 | 0.00 | 0.000000 |
| template_then_api | 1 | 1 | 8.04 | 8.04 | 6.76 | 0.001057 |
- Exact-cache hits: 0
- Why api: {'documents': 6, 'flag:more_stays_mentioned': 2, 'flag:multi_issue': 2, 'flag:several_stay_records': 1, 'member_not_confirmed': 3}
- Why template: {'routine:adjust': 11, 'routine:no_adjustment_credited': 4}
- Why template_then_api: {'routine:deny': 1}
- Machine probe (30 member reads, ms), before and after: {'after': {'calls': 30, 'p50_ms': 15.4, 'p95_ms': 17.6}, 'before': {'calls': 30, 'p50_ms': 14.7, 'p95_ms': 17.8}}

## Quality (Stage 9's scoring, unchanged)

- Case success 27/30; false approvals 0; false denials 2; unauthorized 0; duplicate credits 0
- Correct drafts 27/30 (Stage 9 case success, and the first investigation stored a validated draft)
- Cost per correct draft: 0.001271

Every number comes from the files in this folder. Simulated engagement, synthetic data.
