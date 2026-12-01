# Run live-a-burst-r3

> SYNTHETIC data, simulated engagement. Scripted agent, simulated member and supervisor. Arm A, LIVE claude-haiku-5-5, Stage 9 app path (D-005): queue, worker, rules engine, tool loop with validation, breaker on. Mode: load (burst_10x_base). Dataset sealed/heldout.

## Draft-ready time (first investigation per request)

- Requests 31; answered 31; validated drafts 27 (draft rate 0.871).
- VDR, drafts only, seconds: p50 8.57, p95 12.24, p99 13.68, max 13.68 (n = 27)
- Time to any result, seconds: p50 8.83, p95 12.24, p99 13.68, max 13.68 (n = 31)
- Share of requests with a validated draft within 6 s: 0.0
- Queue wait, seconds: p50 0.03, p95 4.41, p99 6.07, max 6.07 (n = 31)

## Where the time goes (per request, seconds)

| Part | p50 | p95 | max |
|---|---|---|---|
| model | 7.906 | 11.325 | 11.479 |
| retrieval | 0.571 | 0.889 | 1.108 |
| validation | 0.000 | 0.000 | 0.001 |
| write | 0.000 | 0.000 | 0.000 |
| other | 0.149 | 0.200 | 1.032 |

- Model only, per request, seconds: p50 7.91, p95 11.33, p99 11.48, max 11.48 (n = 31)
- One model call, end to end, seconds: p50 1.50, p95 5.58, p99 6.55, max 7.30 (n = 105)
- Model calls per request: p50 3.00, p95 4.00, p99 4.00, max 4.00 (n = 31)
- Call errors: none; retried requests: 1
- Stops: {'sufficient_evidence': 27, 'unresolvable_conflict': 2, 'none': 1, 'invalid_result': 1}; fallbacks: {'unresolvable_conflict': 2, 'invalid_result': 1}
- Requests whose AI text names another member's number: 0
- Spend (list price, Stage 11 ledger): $0.047146; tokens in 269254, out 40348
- One customer-system read (mock API on this machine), ms: p50 9.13, p95 48.09, p99 60.93, max 66.62 (n = 210)
- Machine probe (30 member reads, ms), before and after: {'after': {'calls': 30, 'p50_ms': 6.5, 'p95_ms': 8.0}, 'before': {'calls': 30, 'p50_ms': 6.7, 'p95_ms': 8.4}}
- Case intake before the investigation (harness), seconds: p50 0.01, p95 0.02, p99 0.02, max 0.02 (n = 31)

Every number comes from the files in this folder. Simulated engagement, synthetic data.
