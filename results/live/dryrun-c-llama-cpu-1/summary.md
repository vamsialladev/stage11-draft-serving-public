# Run dryrun-c-llama-cpu-1

> SYNTHETIC data, simulated engagement. Scripted agent, simulated member and supervisor. Arm A, LIVE ARM C config 1: local/qwen2.5-1.5b-instruct-q4km (self-hosted, OpenAI-compatible), Stage 9 app path (D-005): queue, worker, rules engine, tool loop with validation, breaker on. Mode: sequential (base (sequential: about 0.02 requests in flight at the base rate, targets.yaml)). Dataset s9v1/dev.

## Draft-ready time (first investigation per request)

- Requests 2; answered 2; validated drafts 0 (draft rate 0.0).
- VDR, drafts only, seconds: n = 0
- Time to any result, seconds: p50 0.69, p95 0.80, p99 0.80, max 0.80 (n = 2)
- Share of requests with a validated draft within 6 s: 0.0
- Queue wait, seconds: p50 0.02, p95 0.03, p99 0.03, max 0.03 (n = 2)

## Where the time goes (per request, seconds)

| Part | p50 | p95 | max |
|---|---|---|---|
| model | 0.014 | 0.018 | 0.018 |
| retrieval | 0.580 | 0.616 | 0.616 |
| validation | 0.000 | 0.000 | 0.000 |
| write | 0.000 | 0.000 | 0.000 |
| other | 0.073 | 0.142 | 0.142 |

- Model only, per request, seconds: p50 0.01, p95 0.02, p99 0.02, max 0.02 (n = 2)
- One model call, end to end, seconds: n = 0
- Model calls per request: p50 1.00, p95 1.00, p99 1.00, max 1.00 (n = 2)
- Call errors: {'ProviderRejected:status_404': 2}; retried requests: 0
- Stops: {'provider_rejected': 2}; fallbacks: {'provider_rejected': 2}
- Requests whose AI text names another member's number: 0
- Spend (list price, Stage 11 ledger): $0.000000; tokens in 0, out 0
- One customer-system read (mock API on this machine), ms: p50 10.65, p95 65.01, p99 65.01, max 65.01 (n = 12)
- Machine probe (30 member reads, ms), before and after: {'after': {'calls': 30, 'p50_ms': 7.9, 'p95_ms': 13.6}, 'before': {'calls': 30, 'p50_ms': 12.2, 'p95_ms': 15.8}}

## Quality (Stage 9's scoring, unchanged)

- Case success 2/2; false approvals 0; false denials 0; unauthorized 0; duplicate credits 0
- Correct drafts 0/2 (Stage 9 case success, and the first investigation stored a validated draft)
- Cost per correct draft: None

Every number comes from the files in this folder. Simulated engagement, synthetic data.
