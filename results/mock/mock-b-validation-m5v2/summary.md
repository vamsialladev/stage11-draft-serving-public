# Run mock-b-validation-m5v2

> SYNTHETIC data, simulated engagement. Scripted agent, simulated member and supervisor. Arm A, ARM B (templates + exact cache) over MOCK mock-rules-v1, Stage 9 app path (D-005): queue, worker, rules engine, tool loop with validation, breaker on. Mode: sequential (base (sequential: about 0.02 requests in flight at the base rate, targets.yaml)). Dataset s9v1/validation.
> **MOCK model:** this run proves the pipeline. It says nothing about quality or real latency.

## Draft-ready time (first investigation per request)

- Requests 30; answered 30; validated drafts 27 (draft rate 0.9).
- VDR, drafts only, seconds: p50 2.19, p95 3.49, p99 3.65, max 3.65 (n = 27)
- Time to any result, seconds: p50 2.18, p95 3.49, p99 3.65, max 3.65 (n = 30)
- Share of requests with a validated draft within 6 s: 0.9
- Queue wait, seconds: p50 0.04, p95 0.08, p99 0.08, max 0.08 (n = 30)

## Where the time goes (per request, seconds)

| Part | p50 | p95 | max |
|---|---|---|---|
| model | 0.001 | 0.006 | 0.009 |
| retrieval | 1.859 | 3.087 | 3.250 |
| validation | 0.000 | 0.001 | 0.004 |
| write | 0.000 | 0.000 | 0.000 |
| other | 0.236 | 0.429 | 0.605 |

- Model only, per request, seconds: p50 0.00, p95 0.01, p99 0.01, max 0.01 (n = 30)
- One model call, end to end, seconds: p50 0.00, p95 0.00, p99 0.01, max 0.01 (n = 69)
- Model calls per request: p50 2.00, p95 3.00, p99 4.00, max 4.00 (n = 30)
- Call errors: none; retried requests: 0
- Stops: {'invalid_result': 1, 'sufficient_evidence': 27, 'unresolvable_conflict': 1, 'repeated_tool_calls': 1}; fallbacks: {'invalid_result': 1, 'unresolvable_conflict': 1, 'repeated_tool_calls': 1}
- Requests whose AI text names another member's number: 0
- Spend (list price, Stage 11 ledger): $0.000000; tokens in 4128, out 1040
- One customer-system read (mock API on this machine), ms: p50 29.62, p95 158.58, p99 181.34, max 192.48 (n = 204)

## Arm B routes (first investigation per request)

| Route | Requests | Drafts | VDR p50 s | VDR p95 s | Model p50 s | Cost $ |
|---|---|---|---|---|---|---|
| api | 8 | 6 | 2.70 | 3.65 | 0.00 | 0.000000 |
| template | 21 | 21 | 2.00 | 2.84 | 0.00 | 0.000000 |
| template_then_api | 1 | 0 | n/a | n/a | 0.00 | 0.000000 |
- Exact-cache hits: 0
- Why api: {'action:request_info': 1, 'documents': 1, 'flag:attachment_not_read': 1, 'flag:more_stays_mentioned': 1, 'flag:multi_issue': 1, 'flag:non_english': 1, 'flag:several_stay_records': 1, 'no_single_stay': 1}
- Why template: {'routine:adjust': 12, 'routine:deny': 2, 'routine:no_adjustment_credited': 3, 'routine:no_adjustment_pending': 1, 'routine:not_checked_out': 1, 'routine:wait_until': 2}
- Why template_then_api: {'routine:escalate': 1}
- Machine probe (30 member reads, ms), before and after: {'after': {'calls': 30, 'p50_ms': 23.0, 'p95_ms': 32.2}, 'before': {'calls': 30, 'p50_ms': 24.8, 'p95_ms': 51.1}}

## Quality (Stage 9's scoring, unchanged)

- Case success 30/30; false approvals 0; false denials 0; unauthorized 0; duplicate credits 0
- Correct drafts 27/30 (Stage 9 case success, and the first investigation stored a validated draft)
- Cost per correct draft: 0.0

Every number comes from the files in this folder. Simulated engagement, synthetic data.
