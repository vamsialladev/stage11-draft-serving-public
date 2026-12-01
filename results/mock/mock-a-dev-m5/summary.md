# Run mock-a-dev-m5

> SYNTHETIC data, simulated engagement. Scripted agent, simulated member and supervisor. Arm A, MOCK mock-rules-v1, Stage 9 app path (D-005): queue, worker, rules engine, tool loop with validation, breaker on. Mode: sequential (base (sequential: about 0.02 requests in flight at the base rate, targets.yaml)). Dataset s9v1/dev.
> **MOCK model:** this run proves the pipeline. It says nothing about quality or real latency.

## Draft-ready time (first investigation per request)

- Requests 100; answered 100; validated drafts 93 (draft rate 0.93).
- VDR, drafts only, seconds: p50 2.93, p95 6.48, p99 10.59, max 10.59 (n = 93)
- Time to any result, seconds: p50 2.84, p95 5.84, p99 8.10, max 10.59 (n = 100)
- Share of requests with a validated draft within 6 s: 0.88
- Queue wait, seconds: p50 0.06, p95 0.30, p99 0.55, max 0.61 (n = 100)

## Where the time goes (per request, seconds)

| Part | p50 | p95 | max |
|---|---|---|---|
| model | 0.001 | 0.005 | 0.075 |
| retrieval | 2.296 | 5.170 | 7.781 |
| validation | 0.000 | 0.000 | 0.027 |
| write | 0.000 | 0.000 | 0.000 |
| other | 0.348 | 1.148 | 2.685 |

- Model only, per request, seconds: p50 0.00, p95 0.01, p99 0.05, max 0.07 (n = 100)
- One model call, end to end, seconds: p50 0.00, p95 0.00, p99 0.01, max 0.07 (n = 296)
- Model calls per request: p50 3.00, p95 3.00, p99 3.00, max 4.00 (n = 100)
- Call errors: none; retried requests: 0
- Stops: {'sufficient_evidence': 90, 'unresolvable_conflict': 2, 'missing_information': 3, 'repeated_tool_calls': 4, 'invalid_result': 1}; fallbacks: {'unresolvable_conflict': 2, 'repeated_tool_calls': 4, 'invalid_result': 1}
- Requests whose AI text names another member's number: 0
- Spend (list price, Stage 11 ledger): $0.000000; tokens in 40744, out 11840
- One customer-system read (mock API on this machine), ms: p50 43.95, p95 241.95, p99 354.96, max 500.47 (n = 688)
- Machine probe (30 member reads, ms), before and after: {'after': {'calls': 30, 'p50_ms': 24.2, 'p95_ms': 77.1}, 'before': {'calls': 30, 'p50_ms': 16.7, 'p95_ms': 23.9}}

## Quality (Stage 9's scoring, unchanged)

- Case success 95/100; false approvals 0; false denials 1; unauthorized 0; duplicate credits 0
- Correct drafts 88/100 (Stage 9 case success, and the first investigation stored a validated draft)
- Cost per correct draft: 0.0

Every number comes from the files in this folder. Simulated engagement, synthetic data.
