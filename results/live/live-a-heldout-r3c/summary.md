# Run live-a-heldout-r3c

> SYNTHETIC data, simulated engagement. Scripted agent, simulated member and supervisor. Arm A, LIVE claude-haiku-5-5, Stage 9 app path (D-005): queue, worker, rules engine, tool loop with validation, breaker on. Mode: sequential (base (sequential: about 0.02 requests in flight at the base rate, targets.yaml)). Dataset sealed/heldout.

## Draft-ready time (first investigation per request)

- Requests 80; answered 80; validated drafts 75 (draft rate 0.9375).
- VDR, drafts only, seconds: p50 10.74, p95 16.41, p99 33035.26, max 33035.26 (n = 75)
- Time to any result, seconds: p50 10.65, p95 16.17, p99 33035.26, max 33035.26 (n = 80)
- Share of requests with a validated draft within 6 s: 0.0
- Queue wait, seconds: p50 0.05, p95 0.21, p99 0.51, max 0.51 (n = 80)

## Where the time goes (per request, seconds)

| Part | p50 | p95 | max |
|---|---|---|---|
| model | 7.472 | 13.029 | 33031.358 |
| retrieval | 2.124 | 4.852 | 15.641 |
| validation | 0.001 | 0.004 | 0.015 |
| write | 0.000 | 0.000 | 0.000 |
| other | 0.446 | 1.163 | 6.494 |

- Model only, per request, seconds: p50 7.47, p95 13.03, p99 33031.36, max 33031.36 (n = 80)
- One model call, end to end, seconds: p50 1.41, p95 5.53, p99 7.13, max 33028.49 (n = 273)
- Model calls per request: p50 3.00, p95 4.00, p99 5.00, max 5.00 (n = 80)
- Call errors: none; retried requests: 0
- Stops: {'sufficient_evidence': 73, 'missing_information': 2, 'unresolvable_conflict': 3, 'invalid_result': 2}; fallbacks: {'unresolvable_conflict': 3, 'invalid_result': 2}
- Requests whose AI text names another member's number: 0
- Spend (list price, Stage 11 ledger): $0.146574; tokens in 704493, out 111093
- One customer-system read (mock API on this machine), ms: p50 33.73, p95 228.60, p99 488.04, max 1309.38 (n = 617)
- Machine probe (30 member reads, ms), before and after: {'after': {'calls': 30, 'p50_ms': 20.4, 'p95_ms': 33.0}, 'before': {'calls': 30, 'p50_ms': 27.3, 'p95_ms': 30.6}}

## Quality (Stage 9's scoring, unchanged)

- Case success 78/80; false approvals 0; false denials 0; unauthorized 0; duplicate credits 0
- Correct drafts 73/80 (Stage 9 case success, and the first investigation stored a validated draft)
- Cost per correct draft: 0.002008

Every number comes from the files in this folder. Simulated engagement, synthetic data.
