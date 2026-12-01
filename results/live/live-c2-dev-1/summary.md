# Run live-c2-dev-1

> SYNTHETIC data, simulated engagement. Scripted agent, simulated member and supervisor. Arm C, LIVE ARM C config 2: Qwen/Qwen3-8B (self-hosted, OpenAI-compatible), Stage 9 app path (D-005): queue, worker, rules engine, tool loop with validation, breaker on. Mode: sequential (base (sequential: about 0.02 requests in flight at the base rate, targets.yaml)). Dataset s9v1/dev.

## Draft-ready time (first investigation per request)

- Requests 20; answered 20; validated drafts 16 (draft rate 0.8).
- VDR, drafts only, seconds: p50 27.99, p95 49.01, p99 49.01, max 49.01 (n = 16)
- Time to any result, seconds: p50 28.71, p95 60.08, p99 60.49, max 60.49 (n = 20)
- Share of requests with a validated draft within 6 s: 0.0
- Queue wait, seconds: p50 0.02, p95 0.02, p99 0.03, max 0.03 (n = 20)

## Where the time goes (per request, seconds)

| Part | p50 | p95 | max |
|---|---|---|---|
| model | 28.076 | 59.430 | 59.844 |
| retrieval | 0.498 | 0.772 | 0.781 |
| validation | 0.000 | 0.001 | 0.001 |
| write | 0.000 | 0.000 | 0.000 |
| other | 0.108 | 0.132 | 0.137 |

- Model only, per request, seconds: p50 28.08, p95 59.43, p99 59.84, max 59.84 (n = 20)
- One model call, end to end, seconds: p50 2.25, p95 25.55, p99 28.91, max 28.91 (n = 70)
- Model calls per request: p50 3.00, p95 5.00, p99 5.00, max 5.00 (n = 20)
- Call errors: {'ProviderUnavailable:timeout': 1}; retried requests: 0
- Stops: {'sufficient_evidence': 15, 'unresolvable_conflict': 1, 'missing_information': 1, 'invalid_result': 2, 'deadline': 1}; fallbacks: {'unresolvable_conflict': 1, 'invalid_result': 2, 'deadline': 1}
- Requests whose AI text names another member's number: 0
- Spend (list price, Stage 11 ledger): $0.000000; tokens in 112492, out 9384
- One customer-system read (mock API on this machine), ms: p50 8.43, p95 41.70, p99 61.20, max 61.35 (n = 140)
- Machine probe (30 member reads, ms), before and after: {'after': {'calls': 30, 'p50_ms': 7.0, 'p95_ms': 8.0}, 'before': {'calls': 30, 'p50_ms': 7.1, 'p95_ms': 8.6}}

## Quality (Stage 9's scoring, unchanged)

- Case success 17/20; false approvals 1; false denials 1; unauthorized 0; duplicate credits 0
- Correct drafts 14/20 (Stage 9 case success, and the first investigation stored a validated draft)
- Cost per correct draft: 0.0

Every number comes from the files in this folder. Simulated engagement, synthetic data.
