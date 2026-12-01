# Run mock-smoke-seq-1

> SYNTHETIC data, simulated engagement. Scripted agent, simulated member and supervisor. Arm A, MOCK mock-rules-v1, Stage 9 app path (D-005): queue, worker, rules engine, tool loop with validation, breaker on. Mode: sequential (base (sequential: about 0.02 requests in flight at the base rate, targets.yaml)). Dataset s9v1/dev.
> **MOCK model:** this run proves the pipeline. It says nothing about quality or real latency.

## Draft-ready time (first investigation per request)

- Requests 3; answered 3; validated drafts 3 (draft rate 1.0).
- VDR, drafts only, seconds: p50 1.38, p95 2.19, p99 2.19, max 2.19 (n = 3)
- Time to any result, seconds: p50 1.38, p95 2.19, p99 2.19, max 2.19 (n = 3)
- Share of requests with a validated draft within 6 s: 1.0
- Queue wait, seconds: p50 0.04, p95 0.05, p99 0.05, max 0.05 (n = 3)

## Where the time goes (per request, seconds)

| Part | p50 | p95 | max |
|---|---|---|---|
| model | 0.001 | 0.001 | 0.001 |
| retrieval | 1.188 | 1.791 | 1.791 |
| validation | 0.000 | 0.001 | 0.001 |
| write | 0.000 | 0.000 | 0.000 |
| other | 0.165 | 0.347 | 0.347 |

- Model only, per request, seconds: p50 0.00, p95 0.00, p99 0.00, max 0.00 (n = 3)
- One model call, end to end, seconds: p50 0.00, p95 0.00, p99 0.00, max 0.00 (n = 9)
- Model calls per request: p50 3.00, p95 3.00, p99 3.00, max 3.00 (n = 3)
- Call errors: none; retried requests: 0
- Stops: {'sufficient_evidence': 3}; fallbacks: none
- Requests whose AI text names another member's number: 0
- Spend (list price, Stage 11 ledger): $0.000000; tokens in 1116, out 360

## Quality (Stage 9's scoring, unchanged)

- Case success 3/3; false approvals 0; false denials 0; unauthorized 0; duplicate credits 0
- Correct drafts 3/3 (Stage 9 case success, and the first investigation stored a validated draft)
- Cost per correct draft: 0.0

Every number comes from the files in this folder. Simulated engagement, synthetic data.
