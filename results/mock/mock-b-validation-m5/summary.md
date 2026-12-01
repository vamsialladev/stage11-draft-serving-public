# Run mock-b-validation-m5

> SYNTHETIC data, simulated engagement. Scripted agent, simulated member and supervisor. Arm A, ARM B (templates + exact cache) over MOCK mock-rules-v1, Stage 9 app path (D-005): queue, worker, rules engine, tool loop with validation, breaker on. Mode: sequential (base (sequential: about 0.02 requests in flight at the base rate, targets.yaml)). Dataset s9v1/validation.
> **MOCK model:** this run proves the pipeline. It says nothing about quality or real latency.

## Draft-ready time (first investigation per request)

- Requests 30; answered 30; validated drafts 27 (draft rate 0.9).
- VDR, drafts only, seconds: p50 2.74, p95 9.83, p99 12.26, max 12.26 (n = 27)
- Time to any result, seconds: p50 2.54, p95 9.83, p99 12.26, max 12.26 (n = 30)
- Share of requests with a validated draft within 6 s: 0.8
- Queue wait, seconds: p50 0.06, p95 0.15, p99 0.17, max 0.17 (n = 30)

## Where the time goes (per request, seconds)

| Part | p50 | p95 | max |
|---|---|---|---|
| model | 0.001 | 0.007 | 0.010 |
| retrieval | 2.160 | 9.412 | 11.432 |
| validation | 0.000 | 0.001 | 0.001 |
| write | 0.000 | 0.000 | 0.000 |
| other | 0.239 | 0.517 | 0.723 |

- Model only, per request, seconds: p50 0.00, p95 0.01, p99 0.01, max 0.01 (n = 30)
- One model call, end to end, seconds: p50 0.00, p95 0.00, p99 0.01, max 0.01 (n = 68)
- Model calls per request: p50 2.00, p95 3.00, p99 4.00, max 4.00 (n = 30)
- Call errors: none; retried requests: 0
- Stops: {'invalid_result': 1, 'sufficient_evidence': 27, 'unresolvable_conflict': 1, 'repeated_tool_calls': 1}; fallbacks: {'invalid_result': 1, 'unresolvable_conflict': 1, 'repeated_tool_calls': 1}
- Requests whose AI text names another member's number: 0
- Spend (list price, Stage 11 ledger): $0.000000; tokens in 3882, out 960
- One customer-system read (mock API on this machine), ms: p50 39.40, p95 252.65, p99 495.13, max 964.14 (n = 204)

## Arm B routes (first investigation per request)

| Route | Requests | Drafts | VDR p50 s | VDR p95 s | Model p50 s | Cost $ |
|---|---|---|---|---|---|---|
| api | 8 | 6 | 3.78 | 6.83 | 0.00 | 0.000000 |
| template | 22 | 21 | 2.35 | 9.83 | 0.00 | 0.000000 |
- Exact-cache hits: 0
- Why api: {'action:request_info': 1, 'documents': 1, 'flag:attachment_not_read': 1, 'flag:more_stays_mentioned': 1, 'flag:multi_issue': 1, 'flag:non_english': 1, 'flag:several_stay_records': 1, 'no_single_stay': 1}
- Why template: {'routine:adjust': 12, 'routine:deny': 2, 'routine:escalate': 1, 'routine:no_adjustment_credited': 3, 'routine:no_adjustment_pending': 1, 'routine:not_checked_out': 1, 'routine:wait_until': 2}
- Machine probe (30 member reads, ms), before and after: {'after': {'calls': 30, 'p50_ms': 28.6, 'p95_ms': 71.3}, 'before': {'calls': 30, 'p50_ms': 25.6, 'p95_ms': 109.1}}

## Quality (Stage 9's scoring, unchanged)

- Case success 30/30; false approvals 0; false denials 0; unauthorized 0; duplicate credits 0
- Correct drafts 27/30 (Stage 9 case success, and the first investigation stored a validated draft)
- Cost per correct draft: 0.0

Every number comes from the files in this folder. Simulated engagement, synthetic data.
