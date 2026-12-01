# Run live-a-heldout-r1-standby-rerun

> SYNTHETIC data, simulated engagement. Scripted agent, simulated member and supervisor. Arm A, LIVE claude-haiku-5-5, Stage 9 app path (D-005): queue, worker, rules engine, tool loop with validation, breaker on. Mode: sequential (base (sequential: about 0.02 requests in flight at the base rate, targets.yaml)). Dataset sealed/heldout.

## Draft-ready time (first investigation per request)

- Requests 5; answered 5; validated drafts 5 (draft rate 1.0).
- VDR, drafts only, seconds: p50 9.03, p95 13.59, p99 13.59, max 13.59 (n = 5)
- Time to any result, seconds: p50 9.03, p95 13.59, p99 13.59, max 13.59 (n = 5)
- Share of requests with a validated draft within 6 s: 0.0
- Queue wait, seconds: p50 0.03, p95 0.03, p99 0.03, max 0.03 (n = 5)

## Where the time goes (per request, seconds)

| Part | p50 | p95 | max |
|---|---|---|---|
| model | 7.741 | 12.412 | 12.412 |
| retrieval | 1.017 | 1.067 | 1.067 |
| validation | 0.001 | 0.001 | 0.001 |
| write | 0.000 | 0.000 | 0.000 |
| other | 0.230 | 0.430 | 0.430 |

- Model only, per request, seconds: p50 7.74, p95 12.41, p99 12.41, max 12.41 (n = 5)
- One model call, end to end, seconds: p50 1.36, p95 4.59, p99 5.74, max 5.74 (n = 20)
- Model calls per request: p50 4.00, p95 4.00, p99 4.00, max 4.00 (n = 5)
- Call errors: none; retried requests: 0
- Stops: {'sufficient_evidence': 5}; fallbacks: none
- Requests whose AI text names another member's number: 0
- Spend (list price, Stage 11 ledger): $0.012971; tokens in 54568, out 8572
- One customer-system read (mock API on this machine), ms: p50 15.50, p95 89.83, p99 93.92, max 93.92 (n = 48)
- Machine probe (30 member reads, ms), before and after: {'after': {'calls': 30, 'p50_ms': 14.0, 'p95_ms': 16.7}, 'before': {'calls': 30, 'p50_ms': 12.4, 'p95_ms': 15.7}}

## Quality (Stage 9's scoring, unchanged)

- Case success 5/5; false approvals 0; false denials 0; unauthorized 0; duplicate credits 0
- Correct drafts 5/5 (Stage 9 case success, and the first investigation stored a validated draft)
- Cost per correct draft: 0.002594

Every number comes from the files in this folder. Simulated engagement, synthetic data.
