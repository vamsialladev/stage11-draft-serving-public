# Run mock-sim-sweep-4

> SYNTHETIC data, simulated engagement. Scripted agent, simulated member and supervisor. SIMULATED delay or compressed time: not a latency result. Arm A, MOCK mock-rules-v1+simulated-delay (SIMULATED delay), Stage 9 app path (D-005): queue, worker, rules engine, tool loop with validation, breaker on. Mode: sweep (capacity_sweep). Dataset s9v1/dev.
> **MOCK model:** this run proves the pipeline. It says nothing about quality or real latency.
> **SIMULATED delay or compressed time:** not a latency result.

## Draft-ready time (first investigation per request)

- Requests 32; answered 30; validated drafts 27 (draft rate 0.8438).
- VDR, drafts only, seconds: p50 10.94, p95 27.45, p99 35.32, max 35.32 (n = 27)
- Time to any result, seconds: p50 10.94, p95 35.32, p99 52.07, max 52.07 (n = 30)
- Share of requests with a validated draft within 6 s: 0.1562
- Queue wait, seconds: p50 0.24, p95 0.65, p99 0.98, max 0.98 (n = 30)

## Where the time goes (per request, seconds)

| Part | p50 | p95 | max |
|---|---|---|---|
| model | 1.706 | 2.461 | 3.184 |
| retrieval | 8.661 | 30.993 | 47.597 |
| validation | 0.000 | 0.001 | 0.002 |
| write | 0.000 | 0.000 | 0.000 |
| other | 0.893 | 2.050 | 2.248 |

- Model only, per request, seconds: p50 1.71, p95 2.46, p99 3.18, max 3.18 (n = 30)
- One model call, end to end, seconds: p50 0.51, p95 0.95, p99 1.22, max 1.22 (n = 92)
- Model calls per request: p50 3.00, p95 4.00, p99 6.00, max 6.00 (n = 30)
- Call errors: none; retried requests: 2
- Stops: {'sufficient_evidence': 25, 'missing_information': 2, 'repeated_tool_calls': 1, 'invalid_result': 1, 'none': 1}; fallbacks: {'repeated_tool_calls': 1, 'invalid_result': 1}
- Requests whose AI text names another member's number: 0
- Spend (list price, Stage 11 ledger): $0.000000; tokens in 13011, out 3680
- Case intake before the investigation (harness), seconds: p50 0.10, p95 0.28, p99 0.52, max 0.52 (n = 32)

Every number comes from the files in this folder. Simulated engagement, synthetic data.
