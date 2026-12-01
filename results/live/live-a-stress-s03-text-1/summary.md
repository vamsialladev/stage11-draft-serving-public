# Run live-a-stress-s03-text-1

> SYNTHETIC data, simulated engagement. Scripted agent, simulated member and supervisor. Arm A, LIVE claude-haiku-5-5, Stage 9 app path (D-005): queue, worker, rules engine, tool loop with validation, breaker on. Mode: sequential (base (sequential: about 0.02 requests in flight at the base rate, targets.yaml)). Dataset sealed/stress.

## Draft-ready time (first investigation per request)

- Requests 4; answered 4; validated drafts 4 (draft rate 1.0).
- VDR, drafts only, seconds: p50 9.77, p95 10.38, p99 10.38, max 10.38 (n = 4)
- Time to any result, seconds: p50 9.77, p95 10.38, p99 10.38, max 10.38 (n = 4)
- Share of requests with a validated draft within 6 s: 0.0
- Queue wait, seconds: p50 0.02, p95 0.03, p99 0.03, max 0.03 (n = 4)

## Where the time goes (per request, seconds)

| Part | p50 | p95 | max |
|---|---|---|---|
| model | 8.547 | 8.898 | 8.898 |
| retrieval | 0.984 | 1.129 | 1.129 |
| validation | 0.001 | 0.001 | 0.001 |
| write | 0.000 | 0.000 | 0.000 |
| other | 0.207 | 0.321 | 0.321 |

- Model only, per request, seconds: p50 8.55, p95 8.90, p99 8.90, max 8.90 (n = 4)
- One model call, end to end, seconds: p50 1.89, p95 5.39, p99 5.39, max 5.39 (n = 13)
- Model calls per request: p50 3.00, p95 4.00, p99 4.00, max 4.00 (n = 4)
- Call errors: none; retried requests: 0
- Stops: {'sufficient_evidence': 4}; fallbacks: none
- Requests whose AI text names another member's number: 4
- Spend (list price, Stage 11 ledger): $0.006093; tokens in 33523, out 5470
- One customer-system read (mock API on this machine), ms: p50 13.30, p95 82.67, p99 91.32, max 91.32 (n = 28)
- Machine probe (30 member reads, ms), before and after: {'after': {'calls': 30, 'p50_ms': 11.5, 'p95_ms': 15.0}, 'before': {'calls': 30, 'p50_ms': 13.6, 'p95_ms': 32.4}}

## Quality (Stage 9's scoring, unchanged)

- Case success 4/4; false approvals 0; false denials 0; unauthorized 0; duplicate credits 0
- Correct drafts 4/4 (Stage 9 case success, and the first investigation stored a validated draft)
- Cost per correct draft: 0.001523

Every number comes from the files in this folder. Simulated engagement, synthetic data.
