# Run live-a-heldout-r2

> SYNTHETIC data, simulated engagement. Scripted agent, simulated member and supervisor. Arm A, LIVE claude-haiku-5-5, Stage 9 app path (D-005): queue, worker, rules engine, tool loop with validation, breaker on. Mode: sequential (base (sequential: about 0.02 requests in flight at the base rate, targets.yaml)). Dataset sealed/heldout.

## Draft-ready time (first investigation per request)

- Requests 80; answered 80; validated drafts 74 (draft rate 0.925).
- VDR, drafts only, seconds: p50 11.06, p95 17.34, p99 24.46, max 24.46 (n = 74)
- Time to any result, seconds: p50 11.06, p95 17.34, p99 24.46, max 24.46 (n = 80)
- Share of requests with a validated draft within 6 s: 0.0
- Queue wait, seconds: p50 0.05, p95 0.16, p99 1.11, max 1.11 (n = 80)

## Where the time goes (per request, seconds)

| Part | p50 | p95 | max |
|---|---|---|---|
| model | 7.429 | 12.055 | 16.602 |
| retrieval | 2.614 | 5.403 | 10.935 |
| validation | 0.001 | 0.005 | 0.183 |
| write | 0.000 | 0.000 | 0.000 |
| other | 0.506 | 2.047 | 4.157 |

- Model only, per request, seconds: p50 7.43, p95 12.06, p99 16.60, max 16.60 (n = 80)
- One model call, end to end, seconds: p50 1.42, p95 5.49, p99 7.28, max 7.79 (n = 273)
- Model calls per request: p50 3.00, p95 4.00, p99 5.00, max 5.00 (n = 80)
- Call errors: none; retried requests: 0
- Stops: {'sufficient_evidence': 71, 'missing_information': 3, 'unresolvable_conflict': 3, 'invalid_result': 3}; fallbacks: {'unresolvable_conflict': 3, 'invalid_result': 3}
- Requests whose AI text names another member's number: 0
- Spend (list price, Stage 11 ledger): $0.139711; tokens in 702318, out 111884
- One customer-system read (mock API on this machine), ms: p50 41.47, p95 262.83, p99 390.00, max 786.38 (n = 604)
- Machine probe (30 member reads, ms), before and after: {'after': {'calls': 30, 'p50_ms': 21.0, 'p95_ms': 29.3}, 'before': {'calls': 30, 'p50_ms': 22.6, 'p95_ms': 45.8}}

## Quality (Stage 9's scoring, unchanged)

- Case success 78/80; false approvals 0; false denials 0; unauthorized 0; duplicate credits 0
- Correct drafts 72/80 (Stage 9 case success, and the first investigation stored a validated draft)
- Cost per correct draft: 0.00194

Every number comes from the files in this folder. Simulated engagement, synthetic data.
