# Run mock-sim-sweep-1

> SYNTHETIC data, simulated engagement. Scripted agent, simulated member and supervisor. SIMULATED delay or compressed time: not a latency result. Arm A, MOCK mock-rules-v1+simulated-delay (SIMULATED delay), Stage 9 app path (D-005): queue, worker, rules engine, tool loop with validation, breaker on. Mode: sweep (capacity_sweep). Dataset s9v1/dev.
> **MOCK model:** this run proves the pipeline. It says nothing about quality or real latency.
> **SIMULATED delay or compressed time:** not a latency result.

## Draft-ready time (first investigation per request)

- Requests 4; answered 4; validated drafts 4 (draft rate 1.0).
- VDR, drafts only, seconds: p50 2.43, p95 3.23, p99 3.23, max 3.23 (n = 4)
- Time to any result, seconds: p50 2.43, p95 3.23, p99 3.23, max 3.23 (n = 4)
- Share of requests with a validated draft within 6 s: 1.0
- Queue wait, seconds: p50 0.04, p95 0.07, p99 0.07, max 0.07 (n = 4)

## Where the time goes (per request, seconds)

| Part | p50 | p95 | max |
|---|---|---|---|
| model | 1.203 | 1.782 | 1.782 |
| retrieval | 0.829 | 1.262 | 1.262 |
| validation | 0.000 | 0.000 | 0.000 |
| write | 0.000 | 0.000 | 0.000 |
| other | 0.139 | 0.297 | 0.297 |

- Model only, per request, seconds: p50 1.20, p95 1.78, p99 1.78, max 1.78 (n = 4)
- One model call, end to end, seconds: p50 0.51, p95 0.81, p99 0.81, max 0.81 (n = 11)
- Model calls per request: p50 3.00, p95 3.00, p99 3.00, max 3.00 (n = 4)
- Call errors: none; retried requests: 0
- Stops: {'sufficient_evidence': 3, 'missing_information': 1}; fallbacks: none
- Requests whose AI text names another member's number: 0
- Spend (list price, Stage 11 ledger): $0.000000; tokens in 1924, out 440
- Case intake before the investigation (harness), seconds: p50 0.02, p95 0.04, p99 0.04, max 0.04 (n = 4)

Every number comes from the files in this folder. Simulated engagement, synthetic data.
