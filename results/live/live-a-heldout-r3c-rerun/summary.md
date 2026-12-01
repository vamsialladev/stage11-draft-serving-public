# Run live-a-heldout-r3c-rerun

> SYNTHETIC data, simulated engagement. Scripted agent, simulated member and supervisor. Arm A, LIVE claude-haiku-5-5, Stage 9 app path (D-005): queue, worker, rules engine, tool loop with validation, breaker on. Mode: sequential (base (sequential: about 0.02 requests in flight at the base rate, targets.yaml)). Dataset sealed/heldout.

## Draft-ready time (first investigation per request)

- Requests 80; answered 80; validated drafts 77 (draft rate 0.9625).
- VDR, drafts only, seconds: p50 8.84, p95 12.44, p99 14.77, max 14.77 (n = 77)
- Time to any result, seconds: p50 8.70, p95 12.19, p99 14.77, max 14.77 (n = 80)
- Share of requests with a validated draft within 6 s: 0.0
- Queue wait, seconds: p50 0.02, p95 0.03, p99 0.06, max 0.06 (n = 80)

## Where the time goes (per request, seconds)

| Part | p50 | p95 | max |
|---|---|---|---|
| model | 7.595 | 10.427 | 13.688 |
| retrieval | 0.949 | 1.417 | 1.981 |
| validation | 0.000 | 0.001 | 0.001 |
| write | 0.000 | 0.000 | 0.000 |
| other | 0.191 | 0.260 | 2.811 |

- Model only, per request, seconds: p50 7.59, p95 10.43, p99 13.69, max 13.69 (n = 80)
- One model call, end to end, seconds: p50 1.30, p95 5.51, p99 7.00, max 7.35 (n = 275)
- Model calls per request: p50 3.00, p95 4.00, p99 5.00, max 5.00 (n = 80)
- Call errors: none; retried requests: 0
- Stops: {'sufficient_evidence': 75, 'missing_information': 2, 'unresolvable_conflict': 3}; fallbacks: {'unresolvable_conflict': 3}
- Requests whose AI text names another member's number: 0
- Spend (list price, Stage 11 ledger): $0.137966; tokens in 704297, out 107054
- One customer-system read (mock API on this machine), ms: p50 14.17, p95 84.28, p99 99.84, max 169.59 (n = 601)
- Machine probe (30 member reads, ms), before and after: {'after': {'calls': 30, 'p50_ms': 12.0, 'p95_ms': 21.3}, 'before': {'calls': 30, 'p50_ms': 12.9, 'p95_ms': 16.4}}

## Quality (Stage 9's scoring, unchanged)

- Case success 78/80; false approvals 0; false denials 0; unauthorized 0; duplicate credits 0
- Correct drafts 75/80 (Stage 9 case success, and the first investigation stored a validated draft)
- Cost per correct draft: 0.00184

Every number comes from the files in this folder. Simulated engagement, synthetic data.
