# Run mock-a-validation-m5

> SYNTHETIC data, simulated engagement. Scripted agent, simulated member and supervisor. Arm A, MOCK mock-rules-v1, Stage 9 app path (D-005): queue, worker, rules engine, tool loop with validation, breaker on. Mode: sequential (base (sequential: about 0.02 requests in flight at the base rate, targets.yaml)). Dataset s9v1/validation.
> **MOCK model:** this run proves the pipeline. It says nothing about quality or real latency.

## Draft-ready time (first investigation per request)

- Requests 30; answered 30; validated drafts 27 (draft rate 0.9).
- VDR, drafts only, seconds: p50 2.09, p95 4.02, p99 4.59, max 4.59 (n = 27)
- Time to any result, seconds: p50 2.13, p95 4.02, p99 4.59, max 4.59 (n = 30)
- Share of requests with a validated draft within 6 s: 0.9
- Queue wait, seconds: p50 0.05, p95 0.12, p99 0.16, max 0.16 (n = 30)

## Where the time goes (per request, seconds)

| Part | p50 | p95 | max |
|---|---|---|---|
| model | 0.001 | 0.004 | 0.006 |
| retrieval | 1.770 | 3.333 | 3.549 |
| validation | 0.000 | 0.001 | 0.001 |
| write | 0.000 | 0.000 | 0.000 |
| other | 0.284 | 1.108 | 1.854 |

- Model only, per request, seconds: p50 0.00, p95 0.00, p99 0.01, max 0.01 (n = 30)
- One model call, end to end, seconds: p50 0.00, p95 0.00, p99 0.01, max 0.01 (n = 90)
- Model calls per request: p50 3.00, p95 3.00, p99 4.00, max 4.00 (n = 30)
- Call errors: none; retried requests: 0
- Stops: {'invalid_result': 1, 'sufficient_evidence': 27, 'unresolvable_conflict': 1, 'repeated_tool_calls': 1}; fallbacks: {'invalid_result': 1, 'unresolvable_conflict': 1, 'repeated_tool_calls': 1}
- Requests whose AI text names another member's number: 0
- Spend (list price, Stage 11 ledger): $0.000000; tokens in 11805, out 3600
- One customer-system read (mock API on this machine), ms: p50 29.60, p95 163.08, p99 176.97, max 240.75 (n = 204)
- Machine probe (30 member reads, ms), before and after: {'after': {'calls': 30, 'p50_ms': 25.4, 'p95_ms': 52.3}, 'before': {'calls': 30, 'p50_ms': 24.5, 'p95_ms': 32.4}}

## Quality (Stage 9's scoring, unchanged)

- Case success 30/30; false approvals 0; false denials 0; unauthorized 0; duplicate credits 0
- Correct drafts 27/30 (Stage 9 case success, and the first investigation stored a validated draft)
- Cost per correct draft: 0.0

Every number comes from the files in this folder. Simulated engagement, synthetic data.
