# Run mock-sim-sweep-5

> SYNTHETIC data, simulated engagement. Scripted agent, simulated member and supervisor. SIMULATED delay or compressed time: not a latency result. Arm A, MOCK mock-rules-v1+simulated-delay (SIMULATED delay), Stage 9 app path (D-005): queue, worker, rules engine, tool loop with validation, breaker on. Mode: sweep (capacity_sweep). Dataset s9v1/dev.
> **MOCK model:** this run proves the pipeline. It says nothing about quality or real latency.
> **SIMULATED delay or compressed time:** not a latency result.

## Draft-ready time (first investigation per request)

- Requests 32; answered 29; validated drafts 26 (draft rate 0.8125).
- VDR, drafts only, seconds: p50 10.79, p95 27.84, p99 31.88, max 31.88 (n = 26)
- Time to any result, seconds: p50 11.37, p95 31.88, p99 50.61, max 50.61 (n = 29)
- Share of requests with a validated draft within 6 s: 0.2188
- Queue wait, seconds: p50 0.20, p95 0.47, p99 0.68, max 0.68 (n = 29)

## Where the time goes (per request, seconds)

| Part | p50 | p95 | max |
|---|---|---|---|
| model | 1.661 | 2.697 | 3.194 |
| retrieval | 8.491 | 28.175 | 46.762 |
| validation | 0.000 | 0.001 | 0.002 |
| write | 0.000 | 0.000 | 0.000 |
| other | 0.504 | 1.259 | 1.596 |

- Model only, per request, seconds: p50 1.66, p95 2.70, p99 3.19, max 3.19 (n = 29)
- One model call, end to end, seconds: p50 0.49, p95 0.95, p99 1.19, max 1.19 (n = 92)
- Model calls per request: p50 3.00, p95 6.00, p99 6.00, max 6.00 (n = 29)
- Call errors: none; retried requests: 3
- Stops: {'sufficient_evidence': 24, 'missing_information': 2, 'repeated_tool_calls': 1, 'invalid_result': 1, 'none': 1}; fallbacks: {'repeated_tool_calls': 1, 'invalid_result': 1}
- Requests whose AI text names another member's number: 0
- Spend (list price, Stage 11 ledger): $0.000000; tokens in 12546, out 3680
- Case intake before the investigation (harness), seconds: p50 0.06, p95 0.18, p99 0.20, max 0.20 (n = 32)

Every number comes from the files in this folder. Simulated engagement, synthetic data.
