# Run live-a-heldout-r1

> SYNTHETIC data, simulated engagement. Scripted agent, simulated member and supervisor. Arm A, LIVE claude-haiku-5-5, Stage 9 app path (D-005): queue, worker, rules engine, tool loop with validation, breaker on. Mode: sequential (base (sequential: about 0.02 requests in flight at the base rate, targets.yaml)). Dataset sealed/heldout.

## Draft-ready time (first investigation per request)

- Requests 80; answered 80; validated drafts 77 (draft rate 0.9625).
- VDR, drafts only, seconds: p50 10.37, p95 15.84, p99 327.60, max 327.60 (n = 77)
- Time to any result, seconds: p50 10.32, p95 15.18, p99 327.60, max 327.60 (n = 80)
- Share of requests with a validated draft within 6 s: 0.0
- Queue wait, seconds: p50 0.04, p95 0.13, p99 0.58, max 0.58 (n = 80)

## Where the time goes (per request, seconds)

| Part | p50 | p95 | max |
|---|---|---|---|
| model | 7.995 | 12.655 | 20.914 |
| retrieval | 1.847 | 3.400 | 301.187 |
| validation | 0.001 | 0.001 | 0.003 |
| write | 0.000 | 0.000 | 0.000 |
| other | 0.323 | 0.887 | 5.457 |

- Model only, per request, seconds: p50 7.99, p95 12.65, p99 20.91, max 20.91 (n = 80)
- One model call, end to end, seconds: p50 1.52, p95 5.76, p99 6.58, max 6.97 (n = 275)
- Model calls per request: p50 3.00, p95 5.00, p99 5.00, max 5.00 (n = 80)
- Call errors: {'ProviderUnavailable:APIConnectionError': 1}; retried requests: 0
- Stops: {'sufficient_evidence': 74, 'missing_information': 3, 'unresolvable_conflict': 3}; fallbacks: {'unresolvable_conflict': 3}
- Requests whose AI text names another member's number: 0
- Spend (list price, Stage 11 ledger): $0.146433; tokens in 707773, out 110111
- One customer-system read (mock API on this machine), ms: p50 27.80, p95 208.20, p99 676.48, max 24666.94 (n = 614)
- Machine probe (30 member reads, ms), before and after: {'after': {'calls': 30, 'p50_ms': 21.8, 'p95_ms': 39.4}, 'before': {'calls': 30, 'p50_ms': 23.0, 'p95_ms': 40.1}}

## Quality (Stage 9's scoring, unchanged)

- Case success 78/80; false approvals 0; false denials 0; unauthorized 0; duplicate credits 0
- Correct drafts 75/80 (Stage 9 case success, and the first investigation stored a validated draft)
- Cost per correct draft: 0.001952

Every number comes from the files in this folder. Simulated engagement, synthetic data.
