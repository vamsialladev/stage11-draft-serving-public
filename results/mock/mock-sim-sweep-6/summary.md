# Run mock-sim-sweep-6

> SYNTHETIC data, simulated engagement. Scripted agent, simulated member and supervisor. SIMULATED delay or compressed time: not a latency result. Arm A, MOCK mock-rules-v1+simulated-delay (SIMULATED delay), Stage 9 app path (D-005): queue, worker, rules engine, tool loop with validation, breaker on. Mode: sweep (capacity_sweep). Dataset s9v1/dev.
> **MOCK model:** this run proves the pipeline. It says nothing about quality or real latency.
> **SIMULATED delay or compressed time:** not a latency result.

## Draft-ready time (first investigation per request)

- Requests 32; answered 24; validated drafts 22 (draft rate 0.6875).
- VDR, drafts only, seconds: p50 8.09, p95 204.09, p99 215.46, max 215.46 (n = 22)
- Time to any result, seconds: p50 8.09, p95 204.09, p99 215.46, max 215.46 (n = 24)
- Share of requests with a validated draft within 6 s: 0.1875
- Queue wait, seconds: p50 0.29, p95 158.58, p99 170.88, max 170.88 (n = 24)

## Where the time goes (per request, seconds)

| Part | p50 | p95 | max |
|---|---|---|---|
| model | 1.660 | 4.090 | 4.140 |
| retrieval | 6.128 | 40.153 | 42.880 |
| validation | 0.000 | 0.001 | 0.001 |
| write | 0.000 | 0.000 | 0.000 |
| other | 1.020 | 3.049 | 3.342 |

- Model only, per request, seconds: p50 1.66, p95 4.09, p99 4.14, max 4.14 (n = 24)
- One model call, end to end, seconds: p50 0.50, p95 1.03, p99 1.22, max 1.22 (n = 83)
- Model calls per request: p50 3.00, p95 6.00, p99 6.00, max 6.00 (n = 24)
- Call errors: none; retried requests: 4
- Stops: {'sufficient_evidence': 20, 'missing_information': 2, 'repeated_tool_calls': 1, 'invalid_result': 1}; fallbacks: {'repeated_tool_calls': 1, 'invalid_result': 1}
- Requests whose AI text names another member's number: 0
- Spend (list price, Stage 11 ledger): $0.000000; tokens in 11463, out 3320
- Case intake before the investigation (harness), seconds: p50 0.09, p95 0.54, p99 0.55, max 0.55 (n = 32)

Every number comes from the files in this folder. Simulated engagement, synthetic data.
