# Run live-a-burst-r2

> SYNTHETIC data, simulated engagement. Scripted agent, simulated member and supervisor. Arm A, LIVE claude-haiku-5-5, Stage 9 app path (D-005): queue, worker, rules engine, tool loop with validation, breaker on. Mode: load (burst_10x_base). Dataset sealed/heldout.

## Draft-ready time (first investigation per request)

- Requests 26; answered 26; validated drafts 25 (draft rate 0.9615).
- VDR, drafts only, seconds: p50 8.99, p95 16.80, p99 20.00, max 20.00 (n = 25)
- Time to any result, seconds: p50 8.86, p95 16.80, p99 20.00, max 20.00 (n = 26)
- Share of requests with a validated draft within 6 s: 0.0
- Queue wait, seconds: p50 0.03, p95 7.74, p99 11.43, max 11.43 (n = 26)

## Where the time goes (per request, seconds)

| Part | p50 | p95 | max |
|---|---|---|---|
| model | 7.917 | 11.674 | 13.645 |
| retrieval | 0.573 | 0.682 | 0.842 |
| validation | 0.000 | 0.001 | 0.001 |
| write | 0.000 | 0.000 | 0.000 |
| other | 0.150 | 0.186 | 0.203 |

- Model only, per request, seconds: p50 7.92, p95 11.67, p99 13.65, max 13.65 (n = 26)
- One model call, end to end, seconds: p50 1.46, p95 5.43, p99 5.89, max 5.89 (n = 93)
- Model calls per request: p50 3.00, p95 5.00, p99 6.00, max 6.00 (n = 26)
- Call errors: none; retried requests: 0
- Stops: {'sufficient_evidence': 25, 'unresolvable_conflict': 1}; fallbacks: {'unresolvable_conflict': 1}
- Requests whose AI text names another member's number: 0
- Spend (list price, Stage 11 ledger): $0.042249; tokens in 241859, out 36048
- One customer-system read (mock API on this machine), ms: p50 9.10, p95 48.88, p99 55.69, max 56.67 (n = 171)
- Machine probe (30 member reads, ms), before and after: {'after': {'calls': 30, 'p50_ms': 6.6, 'p95_ms': 8.0}, 'before': {'calls': 30, 'p50_ms': 6.8, 'p95_ms': 8.4}}
- Case intake before the investigation (harness), seconds: p50 0.01, p95 0.02, p99 0.02, max 0.02 (n = 26)

Every number comes from the files in this folder. Simulated engagement, synthetic data.
