# Run mock-sim-sweep-proc-2

> SYNTHETIC data, simulated engagement. Scripted agent, simulated member and supervisor. SIMULATED delay or compressed time: not a latency result. Arm A, MOCK mock-rules-v1+simulated-delay (SIMULATED delay), Stage 9 app path (D-005): queue, worker, rules engine, tool loop with validation, breaker on. Mode: sweep (capacity_sweep). Dataset s9v1/dev.
> **MOCK model:** this run proves the pipeline. It says nothing about quality or real latency.
> **SIMULATED delay or compressed time:** not a latency result.

## Draft-ready time (first investigation per request)

- Requests 24; answered 24; validated drafts 20 (draft rate 0.8333).
- VDR, drafts only, seconds: p50 6.44, p95 13.39, p99 16.22, max 16.22 (n = 20)
- Time to any result, seconds: p50 6.44, p95 15.92, p99 16.22, max 16.22 (n = 24)
- Share of requests with a validated draft within 6 s: 0.3333
- Queue wait, seconds: p50 0.15, p95 1.15, p99 1.23, max 1.23 (n = 24)

## Where the time goes (per request, seconds)

| Part | p50 | p95 | max |
|---|---|---|---|
| model | 1.489 | 1.923 | 2.338 |
| retrieval | 3.958 | 10.991 | 12.380 |
| validation | 0.000 | 0.003 | 0.028 |
| write | 0.000 | 0.000 | 0.000 |
| other | 0.819 | 2.438 | 2.748 |

- Model only, per request, seconds: p50 1.49, p95 1.92, p99 2.34, max 2.34 (n = 24)
- One model call, end to end, seconds: p50 0.51, p95 0.84, p99 1.09, max 1.09 (n = 72)
- Model calls per request: p50 3.00, p95 3.00, p99 4.00, max 4.00 (n = 24)
- Call errors: none; retried requests: 1
- Stops: {'sufficient_evidence': 19, 'missing_information': 1, 'repeated_tool_calls': 2, 'invalid_result': 1, 'none': 1}; fallbacks: {'repeated_tool_calls': 2, 'invalid_result': 1}
- Requests whose AI text names another member's number: 0
- Spend (list price, Stage 11 ledger): $0.000000; tokens in 10304, out 2880
- Case intake before the investigation (harness), seconds: p50 0.06, p95 0.34, p99 0.59, max 0.59 (n = 24)

Every number comes from the files in this folder. Simulated engagement, synthetic data.
