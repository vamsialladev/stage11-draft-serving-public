# Run mock-b-dev-m5v2

> SYNTHETIC data, simulated engagement. Scripted agent, simulated member and supervisor. Arm A, ARM B (templates + exact cache) over MOCK mock-rules-v1, Stage 9 app path (D-005): queue, worker, rules engine, tool loop with validation, breaker on. Mode: sequential (base (sequential: about 0.02 requests in flight at the base rate, targets.yaml)). Dataset s9v1/dev.
> **MOCK model:** this run proves the pipeline. It says nothing about quality or real latency.

## Draft-ready time (first investigation per request)

- Requests 100; answered 100; validated drafts 93 (draft rate 0.93).
- VDR, drafts only, seconds: p50 3.01, p95 6.86, p99 11.11, max 11.11 (n = 93)
- Time to any result, seconds: p50 2.98, p95 6.35, p99 7.67, max 11.11 (n = 100)
- Share of requests with a validated draft within 6 s: 0.86
- Queue wait, seconds: p50 0.07, p95 0.23, p99 0.38, max 0.46 (n = 100)

## Where the time goes (per request, seconds)

| Part | p50 | p95 | max |
|---|---|---|---|
| model | 0.001 | 0.009 | 0.075 |
| retrieval | 2.568 | 5.553 | 9.382 |
| validation | 0.000 | 0.001 | 0.005 |
| write | 0.000 | 0.000 | 0.000 |
| other | 0.347 | 1.150 | 1.841 |

- Model only, per request, seconds: p50 0.00, p95 0.01, p99 0.02, max 0.08 (n = 100)
- One model call, end to end, seconds: p50 0.00, p95 0.00, p99 0.01, max 0.07 (n = 224)
- Model calls per request: p50 2.00, p95 3.00, p99 3.00, max 4.00 (n = 100)
- Call errors: none; retried requests: 0
- Stops: {'sufficient_evidence': 90, 'unresolvable_conflict': 2, 'missing_information': 3, 'repeated_tool_calls': 4, 'invalid_result': 1}; fallbacks: {'unresolvable_conflict': 2, 'repeated_tool_calls': 4, 'invalid_result': 1}
- Requests whose AI text names another member's number: 0
- Spend (list price, Stage 11 ledger): $0.000000; tokens in 13357, out 3120
- One customer-system read (mock API on this machine), ms: p50 45.00, p95 238.71, p99 341.18, max 688.54 (n = 688)

## Arm B routes (first investigation per request)

| Route | Requests | Drafts | VDR p50 s | VDR p95 s | Model p50 s | Cost $ |
|---|---|---|---|---|---|---|
| api | 26 | 21 | 4.49 | 6.91 | 0.00 | 0.000000 |
| template | 72 | 72 | 2.89 | 6.30 | 0.00 | 0.000000 |
| template_then_api | 2 | 0 | n/a | n/a | 0.00 | 0.000000 |
- Exact-cache hits: 0
- Why api: {'action:request_info': 1, 'documents': 6, 'flag:attachment_not_read': 1, 'flag:more_stays_mentioned': 3, 'flag:multi_issue': 3, 'flag:non_english': 3, 'flag:several_stay_records': 4, 'member_not_confirmed': 2, 'no_single_stay': 3}
- Why template: {'routine:adjust': 38, 'routine:deny': 7, 'routine:no_adjustment_credited': 12, 'routine:no_adjustment_pending': 3, 'routine:not_checked_out': 3, 'routine:wait_until': 9}
- Why template_then_api: {'routine:deny': 2}
- Machine probe (30 member reads, ms), before and after: {'after': {'calls': 30, 'p50_ms': 20.9, 'p95_ms': 29.8}, 'before': {'calls': 30, 'p50_ms': 41.7, 'p95_ms': 65.4}}

## Quality (Stage 9's scoring, unchanged)

- Case success 95/100; false approvals 0; false denials 1; unauthorized 0; duplicate credits 0
- Correct drafts 88/100 (Stage 9 case success, and the first investigation stored a validated draft)
- Cost per correct draft: 0.0

Every number comes from the files in this folder. Simulated engagement, synthetic data.
