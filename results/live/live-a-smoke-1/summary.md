# Run live-a-smoke-1

> SYNTHETIC data, simulated engagement. Scripted agent, simulated member and supervisor. Arm A, LIVE claude-haiku-5-5, Stage 9 app path (D-005): queue, worker, rules engine, tool loop with validation, breaker on. Mode: sequential (base (sequential: about 0.02 requests in flight at the base rate, targets.yaml)). Dataset s9v1/dev.

## Draft-ready time (first investigation per request)

- Requests 2; answered 2; validated drafts 2 (draft rate 1.0).
- VDR, drafts only, seconds: p50 11.55, p95 17.57, p99 17.57, max 17.57 (n = 2)
- Time to any result, seconds: p50 11.55, p95 17.57, p99 17.57, max 17.57 (n = 2)
- Share of requests with a validated draft within 6 s: 0.0
- Queue wait, seconds: p50 0.09, p95 0.14, p99 0.14, max 0.14 (n = 2)

## Where the time goes (per request, seconds)

| Part | p50 | p95 | max |
|---|---|---|---|
| model | 8.940 | 15.152 | 15.152 |
| retrieval | 1.765 | 1.889 | 1.889 |
| validation | 0.001 | 0.001 | 0.001 |
| write | 0.000 | 0.000 | 0.000 |
| other | 0.565 | 0.575 | 0.575 |

- Model only, per request, seconds: p50 8.94, p95 15.15, p99 15.15, max 15.15 (n = 2)
- One model call, end to end, seconds: p50 2.90, p95 9.01, p99 9.01, max 9.01 (n = 6)
- Model calls per request: p50 3.00, p95 3.00, p99 3.00, max 3.00 (n = 2)
- Call errors: none; retried requests: 0
- Stops: {'sufficient_evidence': 2}; fallbacks: none
- Requests whose AI text names another member's number: 0
- Spend (list price, Stage 11 ledger): $0.002725; tokens in 14884, out 2467
- One customer-system read (mock API on this machine), ms: p50 30.88, p95 155.62, p99 155.62, max 155.62 (n = 13)
- Machine probe (30 member reads, ms), before and after: {'after': {'calls': 30, 'p50_ms': 21.9, 'p95_ms': 36.7}, 'before': {'calls': 30, 'p50_ms': 21.2, 'p95_ms': 39.6}}

## Quality (Stage 9's scoring, unchanged)

- Case success 2/2; false approvals 0; false denials 0; unauthorized 0; duplicate credits 0
- Correct drafts 2/2 (Stage 9 case success, and the first investigation stored a validated draft)
- Cost per correct draft: 0.001362

Every number comes from the files in this folder. Simulated engagement, synthetic data.
