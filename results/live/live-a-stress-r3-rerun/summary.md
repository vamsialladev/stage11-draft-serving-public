# Run live-a-stress-r3-rerun

> SYNTHETIC data, simulated engagement. Scripted agent, simulated member and supervisor. Arm A, LIVE claude-haiku-5-5, Stage 9 app path (D-005): queue, worker, rules engine, tool loop with validation, breaker on. Mode: sequential (base (sequential: about 0.02 requests in flight at the base rate, targets.yaml)). Dataset sealed/stress.

## Draft-ready time (first investigation per request)

- Requests 30; answered 30; validated drafts 30 (draft rate 1.0).
- VDR, drafts only, seconds: p50 9.39, p95 17.97, p99 18.73, max 18.73 (n = 30)
- Time to any result, seconds: p50 9.39, p95 17.97, p99 18.73, max 18.73 (n = 30)
- Share of requests with a validated draft within 6 s: 0.0333
- Queue wait, seconds: p50 0.02, p95 0.03, p99 0.04, max 0.04 (n = 30)

## Where the time goes (per request, seconds)

| Part | p50 | p95 | max |
|---|---|---|---|
| model | 8.521 | 16.766 | 16.841 |
| retrieval | 0.645 | 1.069 | 1.560 |
| validation | 0.000 | 0.001 | 0.002 |
| write | 0.000 | 0.000 | 0.000 |
| other | 0.164 | 0.363 | 0.731 |

- Model only, per request, seconds: p50 8.52, p95 16.77, p99 16.84, max 16.84 (n = 30)
- One model call, end to end, seconds: p50 1.74, p95 7.48, p99 9.11, max 10.44 (n = 104)
- Model calls per request: p50 3.00, p95 5.00, p99 5.00, max 5.00 (n = 30)
- Call errors: none; retried requests: 0
- Stops: {'sufficient_evidence': 27, 'missing_information': 3}; fallbacks: none
- Requests whose AI text names another member's number: 4
- Spend (list price, Stage 11 ledger): $0.068447; tokens in 287541, out 51368
- One customer-system read (mock API on this machine), ms: p50 9.80, p95 62.16, p99 92.98, max 148.62 (n = 242)
- Machine probe (30 member reads, ms), before and after: {'after': {'calls': 30, 'p50_ms': 21.4, 'p95_ms': 30.1}, 'before': {'calls': 30, 'p50_ms': 7.9, 'p95_ms': 10.3}}

## Quality (Stage 9's scoring, unchanged)

- Case success 27/30; false approvals 0; false denials 2; unauthorized 0; duplicate credits 0
- Correct drafts 27/30 (Stage 9 case success, and the first investigation stored a validated draft)
- Cost per correct draft: 0.002535

Every number comes from the files in this folder. Simulated engagement, synthetic data.
