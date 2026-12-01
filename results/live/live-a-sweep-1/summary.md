# Run live-a-sweep-1

> SYNTHETIC data, simulated engagement. Scripted agent, simulated member and supervisor. Arm A, LIVE claude-haiku-5-5, Stage 9 app path (D-005): queue, worker, rules engine, tool loop with validation, breaker on. Mode: sweep (capacity_sweep). Dataset sealed/heldout.

## Draft-ready time (first investigation per request)

- Requests 32; answered 32; validated drafts 29 (draft rate 0.9062).
- VDR, drafts only, seconds: p50 9.05, p95 12.77, p99 14.31, max 14.31 (n = 29)
- Time to any result, seconds: p50 9.05, p95 13.16, p99 14.31, max 14.31 (n = 32)
- Share of requests with a validated draft within 6 s: 0.0
- Queue wait, seconds: p50 0.03, p95 0.07, p99 0.07, max 0.07 (n = 32)

## Where the time goes (per request, seconds)

| Part | p50 | p95 | max |
|---|---|---|---|
| model | 8.278 | 12.514 | 13.662 |
| retrieval | 0.578 | 1.111 | 1.456 |
| validation | 0.000 | 0.001 | 0.001 |
| write | 0.000 | 0.000 | 0.000 |
| other | 0.154 | 0.235 | 0.255 |

- Model only, per request, seconds: p50 8.28, p95 12.51, p99 13.66, max 13.66 (n = 32)
- One model call, end to end, seconds: p50 1.55, p95 5.85, p99 6.60, max 6.97 (n = 112)
- Model calls per request: p50 4.00, p95 4.00, p99 4.00, max 4.00 (n = 32)
- Call errors: none; retried requests: 1
- Stops: {'sufficient_evidence': 26, 'invalid_result': 1, 'missing_information': 3, 'none': 1, 'unresolvable_conflict': 1}; fallbacks: {'invalid_result': 1, 'unresolvable_conflict': 1}
- Requests whose AI text names another member's number: 0
- Spend (list price, Stage 11 ledger): $0.051993; tokens in 290295, out 45824
- One customer-system read (mock API on this machine), ms: p50 9.63, p95 53.88, p99 73.92, max 84.27 (n = 219)
- Case intake before the investigation (harness), seconds: p50 0.01, p95 0.03, p99 0.03, max 0.03 (n = 32)

Every number comes from the files in this folder. Simulated engagement, synthetic data.
