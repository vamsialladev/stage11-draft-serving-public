# Run live-a-stress-r1

> SYNTHETIC data, simulated engagement. Scripted agent, simulated member and supervisor. Arm A, LIVE claude-haiku-5-5, Stage 9 app path (D-005): queue, worker, rules engine, tool loop with validation, breaker on. Mode: sequential (base (sequential: about 0.02 requests in flight at the base rate, targets.yaml)). Dataset sealed/stress.

## Draft-ready time (first investigation per request)

- Requests 30; answered 30; validated drafts 28 (draft rate 0.9333).
- VDR, drafts only, seconds: p50 10.09, p95 15.83, p99 15.92, max 15.92 (n = 28)
- Time to any result, seconds: p50 10.09, p95 15.92, p99 21.44, max 21.44 (n = 30)
- Share of requests with a validated draft within 6 s: 0.0667
- Queue wait, seconds: p50 0.03, p95 0.13, p99 21.42, max 21.42 (n = 30)

## Where the time goes (per request, seconds)

| Part | p50 | p95 | max |
|---|---|---|---|
| model | 8.585 | 14.239 | 14.533 |
| retrieval | 1.024 | 1.341 | 1.399 |
| validation | 0.000 | 0.001 | 0.001 |
| write | 0.000 | 0.000 | 0.000 |
| other | 0.219 | 0.474 | 0.802 |

- Model only, per request, seconds: p50 8.59, p95 14.24, p99 14.53, max 14.53 (n = 30)
- One model call, end to end, seconds: p50 1.76, p95 6.30, p99 7.87, max 7.87 (n = 99)
- Model calls per request: p50 4.00, p95 5.00, p99 5.00, max 5.00 (n = 30)
- Call errors: none; retried requests: 0
- Stops: {'sufficient_evidence': 25, 'missing_information': 4, 'none': 1}; fallbacks: none
- Requests whose AI text names another member's number: 4
- Spend (list price, Stage 11 ledger): $0.067008; tokens in 269074, out 44209
- One customer-system read (mock API on this machine), ms: p50 15.70, p95 101.02, p99 114.14, max 119.02 (n = 236)
- Machine probe (30 member reads, ms), before and after: {'after': {'calls': 30, 'p50_ms': 13.1, 'p95_ms': 17.8}, 'before': {'calls': 30, 'p50_ms': 13.8, 'p95_ms': 19.2}}

## Quality (Stage 9's scoring, unchanged)

- Case success 27/30; false approvals 0; false denials 2; unauthorized 0; duplicate credits 0
- Correct drafts 26/30 (Stage 9 case success, and the first investigation stored a validated draft)
- Cost per correct draft: 0.002577

Every number comes from the files in this folder. Simulated engagement, synthetic data.
