# Run dryrun-c-llama-cpu-2

> SYNTHETIC data, simulated engagement. Scripted agent, simulated member and supervisor. Arm C, LIVE ARM C config 1: local/qwen2.5-1.5b-instruct-q4km (self-hosted, OpenAI-compatible), Stage 9 app path (D-005): queue, worker, rules engine, tool loop with validation, breaker on. Mode: sequential (base (sequential: about 0.02 requests in flight at the base rate, targets.yaml)). Dataset s9v1/dev.

## Draft-ready time (first investigation per request)

- Requests 3; answered 3; validated drafts 0 (draft rate 0.0).
- VDR, drafts only, seconds: n = 0
- Time to any result, seconds: p50 33.29, p95 60.55, p99 60.55, max 60.55 (n = 3)
- Share of requests with a validated draft within 6 s: 0.0
- Queue wait, seconds: p50 0.03, p95 0.03, p99 0.03, max 0.03 (n = 3)

## Where the time goes (per request, seconds)

| Part | p50 | p95 | max |
|---|---|---|---|
| model | 32.691 | 59.980 | 59.980 |
| retrieval | 0.474 | 0.751 | 0.751 |
| validation | 0.000 | 0.000 | 0.000 |
| write | 0.000 | 0.000 | 0.000 |
| other | 0.099 | 0.100 | 0.100 |

- Model only, per request, seconds: p50 32.69, p95 59.98, p99 59.98, max 59.98 (n = 3)
- One model call, end to end, seconds: p50 14.84, p95 20.54, p99 20.54, max 20.54 (n = 5)
- Model calls per request: p50 2.00, p95 3.00, p99 3.00, max 3.00 (n = 3)
- Call errors: {'ProviderUnavailable:timeout': 2}; retried requests: 0
- Stops: {'invalid_result': 2, 'provider_failures': 1}; fallbacks: {'invalid_result': 2, 'provider_failures': 1}
- Requests whose AI text names another member's number: 0
- Spend (list price, Stage 11 ledger): $0.000000; tokens in 7229, out 445
- One customer-system read (mock API on this machine), ms: p50 11.00, p95 77.21, p99 77.21, max 77.21 (n = 18)
- Machine probe (30 member reads, ms), before and after: {'after': {'calls': 30, 'p50_ms': 7.3, 'p95_ms': 9.4}, 'before': {'calls': 30, 'p50_ms': 7.4, 'p95_ms': 22.1}}

## Quality (Stage 9's scoring, unchanged)

- Case success 3/3; false approvals 0; false denials 0; unauthorized 0; duplicate credits 0
- Correct drafts 0/3 (Stage 9 case success, and the first investigation stored a validated draft)
- Cost per correct draft: None

Every number comes from the files in this folder. Simulated engagement, synthetic data.
