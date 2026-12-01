# Run live-b3-dev-s9stress-1

> SYNTHETIC data, simulated engagement. Scripted agent, simulated member and supervisor. Arm B, ARM B (templates + exact cache) over LIVE claude-haiku-5-5, Stage 9 app path (D-005): queue, worker, rules engine, tool loop with validation, breaker on. Mode: sequential (base (sequential: about 0.02 requests in flight at the base rate, targets.yaml)). Dataset s9v1/stress.

## Draft-ready time (first investigation per request)

- Requests 30; answered 30; validated drafts 28 (draft rate 0.9333).
- VDR, drafts only, seconds: p50 1.28, p95 14.00, p99 16.02, max 16.02 (n = 28)
- Time to any result, seconds: p50 1.28, p95 16.02, p99 29.81, max 29.81 (n = 30)
- Share of requests with a validated draft within 6 s: 0.5333
- Queue wait, seconds: p50 0.03, p95 0.04, p99 29.78, max 29.78 (n = 30)

## Where the time goes (per request, seconds)

| Part | p50 | p95 | max |
|---|---|---|---|
| model | 0.001 | 12.453 | 14.384 |
| retrieval | 1.072 | 1.774 | 1.857 |
| validation | 0.000 | 0.001 | 0.001 |
| write | 0.000 | 0.000 | 0.000 |
| other | 0.143 | 0.286 | 0.296 |

- Model only, per request, seconds: p50 0.00, p95 12.45, p99 14.38, max 14.38 (n = 30)
- One model call, end to end, seconds: p50 1.21, p95 5.54, p99 7.25, max 7.25 (n = 75)
- Model calls per request: p50 2.00, p95 5.00, p99 5.00, max 5.00 (n = 30)
- Call errors: none; retried requests: 0
- Stops: {'sufficient_evidence': 28, 'missing_information': 1, 'none': 1}; fallbacks: none
- Requests whose AI text names another member's number: 0
- Spend (list price, Stage 11 ledger): $0.029371; tokens in 118543, out 20317
- One customer-system read (mock API on this machine), ms: p50 16.60, p95 96.77, p99 113.47, max 152.80 (n = 217)

## Arm B routes (first investigation per request)

| Route | Requests | Drafts | VDR p50 s | VDR p95 s | Model p50 s | Cost $ |
|---|---|---|---|---|---|---|
| api | 13 | 12 | 10.94 | 16.02 | 10.31 | 0.022032 |
| template | 16 | 16 | 1.21 | 1.33 | 0.00 | 0.000000 |
- Exact-cache hits: 0
- Why api: {'documents': 5, 'flag:more_stays_mentioned': 3, 'flag:multi_issue': 1, 'flag:several_stay_records': 1, 'member_not_confirmed': 1, 'no_single_stay': 2}
- Why template: {'routine:adjust': 12, 'routine:no_adjustment_credited': 4}
- Machine probe (30 member reads, ms), before and after: {'after': {'calls': 30, 'p50_ms': 15.8, 'p95_ms': 18.4}, 'before': {'calls': 30, 'p50_ms': 13.8, 'p95_ms': 17.6}}

## Quality (Stage 9's scoring, unchanged)

- Case success 27/30; false approvals 0; false denials 2; unauthorized 0; duplicate credits 0
- Correct drafts 26/30 (Stage 9 case success, and the first investigation stored a validated draft)
- Cost per correct draft: 0.00113

Every number comes from the files in this folder. Simulated engagement, synthetic data.
