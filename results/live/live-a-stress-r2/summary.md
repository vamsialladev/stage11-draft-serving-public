# Run live-a-stress-r2

> SYNTHETIC data, simulated engagement. Scripted agent, simulated member and supervisor. Arm A, LIVE claude-haiku-5-5, Stage 9 app path (D-005): queue, worker, rules engine, tool loop with validation, breaker on. Mode: sequential (base (sequential: about 0.02 requests in flight at the base rate, targets.yaml)). Dataset sealed/stress.

## Draft-ready time (first investigation per request)

- Requests 30; answered 30; validated drafts 30 (draft rate 1.0).
- VDR, drafts only, seconds: p50 11.05, p95 19.27, p99 23.92, max 23.92 (n = 30)
- Time to any result, seconds: p50 11.05, p95 19.27, p99 23.92, max 23.92 (n = 30)
- Share of requests with a validated draft within 6 s: 0.0333
- Queue wait, seconds: p50 0.03, p95 0.05, p99 0.32, max 0.32 (n = 30)

## Where the time goes (per request, seconds)

| Part | p50 | p95 | max |
|---|---|---|---|
| model | 8.785 | 17.810 | 21.205 |
| retrieval | 1.169 | 2.055 | 2.256 |
| validation | 0.001 | 0.002 | 0.002 |
| write | 0.000 | 0.000 | 0.000 |
| other | 0.266 | 0.858 | 1.252 |

- Model only, per request, seconds: p50 8.79, p95 17.81, p99 21.21, max 21.21 (n = 30)
- One model call, end to end, seconds: p50 1.74, p95 7.37, p99 9.47, max 10.38 (n = 104)
- Model calls per request: p50 3.00, p95 5.00, p99 5.00, max 5.00 (n = 30)
- Call errors: none; retried requests: 0
- Stops: {'sufficient_evidence': 27, 'missing_information': 3}; fallbacks: none
- Requests whose AI text names another member's number: 4
- Spend (list price, Stage 11 ledger): $0.069689; tokens in 287918, out 52785
- One customer-system read (mock API on this machine), ms: p50 19.15, p95 108.35, p99 148.37, max 163.34 (n = 240)
- Machine probe (30 member reads, ms), before and after: {'after': {'calls': 30, 'p50_ms': 20.1, 'p95_ms': 24.1}, 'before': {'calls': 30, 'p50_ms': 10.0, 'p95_ms': 15.0}}

## Quality (Stage 9's scoring, unchanged)

- Case success 27/30; false approvals 0; false denials 2; unauthorized 0; duplicate credits 0
- Correct drafts 27/30 (Stage 9 case success, and the first investigation stored a validated draft)
- Cost per correct draft: 0.002581

Every number comes from the files in this folder. Simulated engagement, synthetic data.
