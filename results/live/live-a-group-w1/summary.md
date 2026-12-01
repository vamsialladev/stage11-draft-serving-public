# Run live-a-group-w1

> SYNTHETIC data, simulated engagement. Scripted agent, simulated member and supervisor. Arm A, LIVE claude-haiku-5-5, Stage 9 app path (D-005): queue, worker, rules engine, tool loop with validation, breaker on. Mode: load (group_100_properties). Dataset sealed/heldout.

## Draft-ready time (first investigation per request)

- Requests 134; answered 134; validated drafts 124 (draft rate 0.9254).
- VDR, drafts only, seconds: p50 27.54, p95 53.98, p99 62.45, max 67.01 (n = 124)
- Time to any result, seconds: p50 28.13, p95 54.39, p99 65.17, max 67.01 (n = 134)
- Share of requests with a validated draft within 6 s: 0.0
- Queue wait, seconds: p50 20.42, p95 45.25, p99 53.96, max 58.61 (n = 134)

## Where the time goes (per request, seconds)

| Part | p50 | p95 | max |
|---|---|---|---|
| model | 7.796 | 11.523 | 17.228 |
| retrieval | 0.569 | 0.842 | 1.606 |
| validation | 0.000 | 0.000 | 0.001 |
| write | 0.000 | 0.000 | 0.000 |
| other | 0.139 | 0.166 | 0.202 |

- Model only, per request, seconds: p50 7.80, p95 11.52, p99 14.53, max 17.23 (n = 134)
- One model call, end to end, seconds: p50 1.48, p95 5.61, p99 6.95, max 11.15 (n = 447)
- Model calls per request: p50 3.00, p95 4.00, p99 5.00, max 5.00 (n = 134)
- Call errors: none; retried requests: 2
- Stops: {'sufficient_evidence': 119, 'missing_information': 5, 'unresolvable_conflict': 6, 'none': 2, 'invalid_result': 2}; fallbacks: {'unresolvable_conflict': 6, 'invalid_result': 2}
- Requests whose AI text names another member's number: 0
- Spend (list price, Stage 11 ledger): $0.206242; tokens in 1146788, out 182715
- One customer-system read (mock API on this machine), ms: p50 8.80, p95 48.36, p99 57.73, max 110.54 (n = 893)
- Machine probe (30 member reads, ms), before and after: {'after': {'calls': 30, 'p50_ms': 6.9, 'p95_ms': 11.0}, 'before': {'calls': 30, 'p50_ms': 6.8, 'p95_ms': 9.5}}
- Case intake before the investigation (harness), seconds: p50 0.01, p95 0.02, p99 0.02, max 0.02 (n = 134)

Every number comes from the files in this folder. Simulated engagement, synthetic data.
