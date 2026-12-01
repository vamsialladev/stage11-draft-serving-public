# Run live-b3-dev-v2-s9stress-1

> SYNTHETIC data, simulated engagement. Scripted agent, simulated member and supervisor. Arm B, ARM B (templates + exact cache) over LIVE claude-haiku-5-5, Stage 9 app path (D-005): queue, worker, rules engine, tool loop with validation, breaker on. Mode: sequential (base (sequential: about 0.02 requests in flight at the base rate, targets.yaml)). Dataset s9v1/stress.

## Draft-ready time (first investigation per request)

- Requests 30; answered 30; validated drafts 30 (draft rate 1.0).
- VDR, drafts only, seconds: p50 1.18, p95 13.44, p99 15.85, max 15.85 (n = 30)
- Time to any result, seconds: p50 1.18, p95 13.44, p99 15.85, max 15.85 (n = 30)
- Share of requests with a validated draft within 6 s: 0.5333
- Queue wait, seconds: p50 0.03, p95 0.03, p99 0.04, max 0.04 (n = 30)

## Where the time goes (per request, seconds)

| Part | p50 | p95 | max |
|---|---|---|---|
| model | 0.001 | 12.351 | 14.418 |
| retrieval | 0.940 | 1.629 | 1.649 |
| validation | 0.000 | 0.001 | 0.001 |
| write | 0.000 | 0.000 | 0.000 |
| other | 0.133 | 0.274 | 0.276 |

- Model only, per request, seconds: p50 0.00, p95 12.35, p99 14.42, max 14.42 (n = 30)
- One model call, end to end, seconds: p50 1.35, p95 6.01, p99 8.27, max 8.27 (n = 83)
- Model calls per request: p50 2.00, p95 4.00, p99 5.00, max 5.00 (n = 30)
- Call errors: none; retried requests: 0
- Stops: {'sufficient_evidence': 28, 'missing_information': 2}; fallbacks: none
- Requests whose AI text names another member's number: 0
- Spend (list price, Stage 11 ledger): $0.028299; tokens in 136246, out 23167
- One customer-system read (mock API on this machine), ms: p50 15.37, p95 80.60, p99 96.53, max 107.13 (n = 223)

## Arm B routes (first investigation per request)

| Route | Requests | Drafts | VDR p50 s | VDR p95 s | Model p50 s | Cost $ |
|---|---|---|---|---|---|---|
| api | 13 | 13 | 11.62 | 15.85 | 10.25 | 0.023888 |
| template | 16 | 16 | 1.05 | 1.43 | 0.00 | 0.000000 |
| template_then_api | 1 | 1 | 8.99 | 8.99 | 8.10 | 0.001341 |
- Exact-cache hits: 0
- Why api: {'documents': 5, 'flag:more_stays_mentioned': 3, 'flag:multi_issue': 1, 'flag:several_stay_records': 1, 'member_not_confirmed': 1, 'no_single_stay': 2}
- Why template: {'routine:adjust': 12, 'routine:no_adjustment_credited': 4}
- Why template_then_api: {'routine:deny': 1}
- Machine probe (30 member reads, ms), before and after: {'after': {'calls': 30, 'p50_ms': 12.5, 'p95_ms': 15.1}, 'before': {'calls': 30, 'p50_ms': 13.9, 'p95_ms': 16.5}}

## Quality (Stage 9's scoring, unchanged)

- Case success 27/30; false approvals 0; false denials 2; unauthorized 0; duplicate credits 0
- Correct drafts 27/30 (Stage 9 case success, and the first investigation stored a validated draft)
- Cost per correct draft: 0.001048

Every number comes from the files in this folder. Simulated engagement, synthetic data.
