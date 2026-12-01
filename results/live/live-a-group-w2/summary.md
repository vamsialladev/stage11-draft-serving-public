# Run live-a-group-w2

> SYNTHETIC data, simulated engagement. Scripted agent, simulated member and supervisor. Arm A, LIVE claude-haiku-5-5, Stage 9 app path (D-005): queue, worker, rules engine, tool loop with validation, breaker on. Mode: load (group_100_properties). Dataset sealed/heldout.

## Draft-ready time (first investigation per request)

- Requests 134; answered 134; validated drafts 122 (draft rate 0.9104).
- VDR, drafts only, seconds: p50 9.56, p95 17.58, p99 19.06, max 21.00 (n = 122)
- Time to any result, seconds: p50 9.56, p95 17.58, p99 19.06, max 21.00 (n = 134)
- Share of requests with a validated draft within 6 s: 0.0
- Queue wait, seconds: p50 0.03, p95 7.60, p99 10.67, max 12.27 (n = 134)

## Where the time goes (per request, seconds)

| Part | p50 | p95 | max |
|---|---|---|---|
| model | 8.184 | 11.808 | 14.144 |
| retrieval | 0.569 | 0.845 | 1.606 |
| validation | 0.000 | 0.001 | 0.001 |
| write | 0.000 | 0.000 | 0.000 |
| other | 0.146 | 0.180 | 0.206 |

- Model only, per request, seconds: p50 8.18, p95 11.81, p99 13.93, max 14.14 (n = 134)
- One model call, end to end, seconds: p50 1.54, p95 5.70, p99 6.78, max 7.77 (n = 461)
- Model calls per request: p50 3.00, p95 4.00, p99 5.00, max 6.00 (n = 134)
- Call errors: none; retried requests: 3
- Stops: {'sufficient_evidence': 116, 'missing_information': 6, 'unresolvable_conflict': 6, 'invalid_result': 3, 'none': 3}; fallbacks: {'unresolvable_conflict': 6, 'invalid_result': 3}
- Requests whose AI text names another member's number: 0
- Spend (list price, Stage 11 ledger): $0.210639; tokens in 1182482, out 184359
- One customer-system read (mock API on this machine), ms: p50 8.75, p95 48.75, p99 55.23, max 85.17 (n = 897)
- Machine probe (30 member reads, ms), before and after: {'after': {'calls': 30, 'p50_ms': 6.6, 'p95_ms': 8.8}, 'before': {'calls': 30, 'p50_ms': 6.8, 'p95_ms': 12.8}}
- Case intake before the investigation (harness), seconds: p50 0.01, p95 0.02, p99 0.03, max 0.03 (n = 134)

Every number comes from the files in this folder. Simulated engagement, synthetic data.
