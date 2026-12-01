# Run live-a-burst-r1-rerun

> SYNTHETIC data, simulated engagement. Scripted agent, simulated member and supervisor. Arm A, LIVE claude-haiku-5-5, Stage 9 app path (D-005): queue, worker, rules engine, tool loop with validation, breaker on. Mode: load (burst_10x_base). Dataset sealed/heldout.

## Draft-ready time (first investigation per request)

- Requests 32; answered 32; validated drafts 31 (draft rate 0.9688).
- VDR, drafts only, seconds: p50 9.93, p95 18.70, p99 23.90, max 23.90 (n = 31)
- Time to any result, seconds: p50 9.93, p95 18.70, p99 23.90, max 23.90 (n = 32)
- Share of requests with a validated draft within 6 s: 0.0
- Queue wait, seconds: p50 0.03, p95 11.01, p99 12.35, max 12.35 (n = 32)

## Where the time goes (per request, seconds)

| Part | p50 | p95 | max |
|---|---|---|---|
| model | 8.191 | 10.809 | 12.501 |
| retrieval | 0.575 | 0.761 | 0.840 |
| validation | 0.000 | 0.001 | 0.001 |
| write | 0.000 | 0.000 | 0.000 |
| other | 0.143 | 0.175 | 0.197 |

- Model only, per request, seconds: p50 8.19, p95 10.81, p99 12.50, max 12.50 (n = 32)
- One model call, end to end, seconds: p50 1.57, p95 6.02, p99 6.58, max 6.86 (n = 109)
- Model calls per request: p50 3.00, p95 4.00, p99 5.00, max 5.00 (n = 32)
- Call errors: none; retried requests: 0
- Stops: {'sufficient_evidence': 31, 'invalid_result': 1}; fallbacks: {'invalid_result': 1}
- Requests whose AI text names another member's number: 0
- Spend (list price, Stage 11 ledger): $0.049615; tokens in 278842, out 43363
- One customer-system read (mock API on this machine), ms: p50 8.85, p95 49.32, p99 56.45, max 70.10 (n = 213)
- Machine probe (30 member reads, ms), before and after: {'after': {'calls': 30, 'p50_ms': 6.8, 'p95_ms': 9.5}, 'before': {'calls': 30, 'p50_ms': 7.5, 'p95_ms': 8.9}}
- Case intake before the investigation (harness), seconds: p50 0.01, p95 0.02, p99 0.02, max 0.02 (n = 32)

Every number comes from the files in this folder. Simulated engagement, synthetic data.
