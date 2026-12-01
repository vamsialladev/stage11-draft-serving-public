# Run live-c2-l40s-dev-1

> SYNTHETIC data, simulated engagement. Scripted agent, simulated member and supervisor. Arm C, LIVE ARM C config 2: Qwen/Qwen3-8B (self-hosted, OpenAI-compatible), Stage 9 app path (D-005): queue, worker, rules engine, tool loop with validation, breaker on. Mode: sequential (base (sequential: about 0.02 requests in flight at the base rate, targets.yaml)). Dataset s9v1/dev.

## Draft-ready time (first investigation per request)

- Requests 20; answered 20; validated drafts 17 (draft rate 0.85).
- VDR, drafts only, seconds: p50 11.46, p95 18.85, p99 18.85, max 18.85 (n = 17)
- Time to any result, seconds: p50 11.46, p95 20.58, p99 23.08, max 23.08 (n = 20)
- Share of requests with a validated draft within 6 s: 0.0
- Queue wait, seconds: p50 0.04, p95 0.04, p99 0.05, max 0.05 (n = 20)

## Where the time goes (per request, seconds)

| Part | p50 | p95 | max |
|---|---|---|---|
| model | 9.824 | 18.933 | 21.473 |
| retrieval | 1.233 | 1.508 | 2.071 |
| validation | 0.000 | 0.001 | 0.002 |
| write | 0.000 | 0.000 | 0.000 |
| other | 0.197 | 0.273 | 0.296 |

- Model only, per request, seconds: p50 9.82, p95 18.93, p99 21.47, max 21.47 (n = 20)
- One model call, end to end, seconds: p50 0.81, p95 8.87, p99 9.60, max 9.60 (n = 69)
- Model calls per request: p50 3.00, p95 5.00, p99 5.00, max 5.00 (n = 20)
- Call errors: none; retried requests: 0
- Stops: {'sufficient_evidence': 16, 'unresolvable_conflict': 1, 'missing_information': 1, 'invalid_result': 2}; fallbacks: {'unresolvable_conflict': 1, 'invalid_result': 2}
- Requests whose AI text names another member's number: 0
- Spend (list price, Stage 11 ledger): $0.000000; tokens in 110853, out 9122
- One customer-system read (mock API on this machine), ms: p50 19.90, p95 111.47, p99 126.69, max 163.80 (n = 139)
- Machine probe (30 member reads, ms), before and after: {'after': {'calls': 30, 'p50_ms': 16.8, 'p95_ms': 28.3}, 'before': {'calls': 30, 'p50_ms': 17.8, 'p95_ms': 23.7}}

## Quality (Stage 9's scoring, unchanged)

- Case success 17/20; false approvals 1; false denials 1; unauthorized 0; duplicate credits 0
- Correct drafts 15/20 (Stage 9 case success, and the first investigation stored a validated draft)
- Cost per correct draft: 0.0

Every number comes from the files in this folder. Simulated engagement, synthetic data.
