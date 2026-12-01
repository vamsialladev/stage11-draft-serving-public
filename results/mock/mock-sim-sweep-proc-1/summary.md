# Run mock-sim-sweep-proc-1

> SYNTHETIC data, simulated engagement. Scripted agent, simulated member and supervisor. SIMULATED delay or compressed time: not a latency result. Arm A, MOCK mock-rules-v1+simulated-delay (SIMULATED delay), Stage 9 app path (D-005): queue, worker, rules engine, tool loop with validation, breaker on. Mode: sweep (capacity_sweep). Dataset s9v1/dev.
> **MOCK model:** this run proves the pipeline. It says nothing about quality or real latency.
> **SIMULATED delay or compressed time:** not a latency result.

## Draft-ready time (first investigation per request)

- Requests 7; answered 7; validated drafts 6 (draft rate 0.8571).
- VDR, drafts only, seconds: p50 6.53, p95 7.58, p99 7.58, max 7.58 (n = 6)
- Time to any result, seconds: p50 6.53, p95 7.58, p99 7.58, max 7.58 (n = 7)
- Share of requests with a validated draft within 6 s: 0.2857
- Queue wait, seconds: p50 0.18, p95 0.26, p99 0.26, max 0.26 (n = 7)

## Where the time goes (per request, seconds)

| Part | p50 | p95 | max |
|---|---|---|---|
| model | 1.425 | 1.926 | 1.926 |
| retrieval | 4.109 | 5.103 | 5.103 |
| validation | 0.000 | 0.003 | 0.003 |
| write | 0.000 | 0.000 | 0.000 |
| other | 0.557 | 0.853 | 0.853 |

- Model only, per request, seconds: p50 1.42, p95 1.93, p99 1.93, max 1.93 (n = 7)
- One model call, end to end, seconds: p50 0.48, p95 0.81, p99 1.01, max 1.01 (n = 20)
- Model calls per request: p50 3.00, p95 3.00, p99 3.00, max 3.00 (n = 7)
- Call errors: none; retried requests: 0
- Stops: {'sufficient_evidence': 5, 'missing_information': 1, 'repeated_tool_calls': 1}; fallbacks: {'repeated_tool_calls': 1}
- Requests whose AI text names another member's number: 0
- Spend (list price, Stage 11 ledger): $0.000000; tokens in 3370, out 800
- Case intake before the investigation (harness), seconds: p50 0.08, p95 0.11, p99 0.11, max 0.11 (n = 7)

Every number comes from the files in this folder. Simulated engagement, synthetic data.
