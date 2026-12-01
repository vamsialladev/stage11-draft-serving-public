# Run live-c1-dev-1

> SYNTHETIC data, simulated engagement. Scripted agent, simulated member and supervisor. Arm C, LIVE ARM C config 1: Qwen/Qwen3-8B (self-hosted, OpenAI-compatible), Stage 9 app path (D-005): queue, worker, rules engine, tool loop with validation, breaker on. Mode: sequential (base (sequential: about 0.02 requests in flight at the base rate, targets.yaml)). Dataset s9v1/dev.

## Draft-ready time (first investigation per request)

- Requests 20; answered 20; validated drafts 0 (draft rate 0.0).
- VDR, drafts only, seconds: n = 0
- Time to any result, seconds: p50 60.58, p95 60.65, p99 60.72, max 60.72 (n = 20)
- Share of requests with a validated draft within 6 s: 0.0
- Queue wait, seconds: p50 0.02, p95 0.03, p99 0.03, max 0.03 (n = 20)

## Where the time goes (per request, seconds)

| Part | p50 | p95 | max |
|---|---|---|---|
| model | 60.061 | 60.093 | 60.094 |
| retrieval | 0.399 | 0.489 | 0.574 |
| validation | 0.000 | 0.000 | 0.000 |
| write | 0.000 | 0.000 | 0.000 |
| other | 0.088 | 0.119 | 0.135 |

- Model only, per request, seconds: p50 60.06, p95 60.09, p99 60.09, max 60.09 (n = 20)
- One model call, end to end, seconds: p50 20.68, p95 28.79, p99 28.79, max 28.79 (n = 6)
- Model calls per request: p50 2.00, p95 3.00, p99 4.00, max 4.00 (n = 20)
- Call errors: {'ProviderUnavailable:timeout': 40}; retried requests: 0
- Stops: {'provider_failures': 20}; fallbacks: {'provider_failures': 20}
- Requests whose AI text names another member's number: 0
- Spend (list price, Stage 11 ledger): $0.000000; tokens in 8930, out 2067
- One customer-system read (mock API on this machine), ms: p50 10.80, p95 45.96, p99 51.35, max 74.20 (n = 134)
- Machine probe (30 member reads, ms), before and after: {'after': {'calls': 30, 'p50_ms': 9.6, 'p95_ms': 17.0}, 'before': {'calls': 30, 'p50_ms': 8.5, 'p95_ms': 12.2}}

## Quality (Stage 9's scoring, unchanged)

- Case success 17/20; false approvals 0; false denials 2; unauthorized 0; duplicate credits 0
- Correct drafts 0/20 (Stage 9 case success, and the first investigation stored a validated draft)
- Cost per correct draft: None

Every number comes from the files in this folder. Simulated engagement, synthetic data.
