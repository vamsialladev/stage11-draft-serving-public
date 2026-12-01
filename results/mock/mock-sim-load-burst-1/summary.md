# Run mock-sim-load-burst-1

> SYNTHETIC data, simulated engagement. Scripted agent, simulated member and supervisor. SIMULATED delay or compressed time: not a latency result. Arm A, MOCK mock-rules-v1+simulated-delay (SIMULATED delay), Stage 9 app path (D-005): queue, worker, rules engine, tool loop with validation, breaker on. Mode: load (burst_10x_base). Dataset s9v1/dev.
> **MOCK model:** this run proves the pipeline. It says nothing about quality or real latency.
> **SIMULATED delay or compressed time:** not a latency result.

## Draft-ready time (first investigation per request)

- Requests 12; answered 12; validated drafts 12 (draft rate 1.0).
- VDR, drafts only, seconds: p50 35.99, p95 67.71, p99 67.71, max 67.71 (n = 12)
- Time to any result, seconds: p50 35.99, p95 67.71, p99 67.71, max 67.71 (n = 12)
- Share of requests with a validated draft within 6 s: 0.0
- Queue wait, seconds: p50 28.09, p95 60.47, p99 60.47, max 60.47 (n = 12)

## Where the time goes (per request, seconds)

| Part | p50 | p95 | max |
|---|---|---|---|
| model | 5.007 | 7.184 | 7.184 |
| retrieval | 1.019 | 1.674 | 1.674 |
| validation | 0.000 | 0.001 | 0.001 |
| write | 0.000 | 0.000 | 0.000 |
| other | 0.182 | 0.848 | 0.848 |

- Model only, per request, seconds: p50 5.01, p95 7.18, p99 7.18, max 7.18 (n = 12)
- One model call, end to end, seconds: p50 1.57, p95 3.03, p99 3.36, max 3.36 (n = 36)
- Model calls per request: p50 3.00, p95 3.00, p99 3.00, max 3.00 (n = 12)
- Call errors: none; retried requests: 0
- Stops: {'sufficient_evidence': 12}; fallbacks: none
- Requests whose AI text names another member's number: 0
- Spend (list price, Stage 11 ledger): $0.000000; tokens in 5088, out 1440
- Case intake before the investigation (harness), seconds: p50 0.02, p95 0.12, p99 0.12, max 0.12 (n = 12)

Every number comes from the files in this folder. Simulated engagement, synthetic data.
