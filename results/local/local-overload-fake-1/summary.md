# Overload drill local-overload-fake-1

> SIMULATED backend (gateway/fake_backend.py): behaviour only. Simulated engagement, synthetic data.

- Capacity (closed loop at 2): 1.3278 completions/s (20/20 ok in 15.062 s)
- Overload: 3.0x = 3.983 requests/s for 60 s: 246 requests
- Statuses: {200: 84, 503: 162}
- Goodput 1.3/s = 0.9791 of capacity
- Refusal latency ms: {'n': 162, 'p50': 10.4, 'p95': 34.3, 'p99': 72.9, 'max': 92.3}
- Accepted latency ms: {'n': 84, 'p50': 4185.6, 'p95': 4610.2, 'p99': 4812.2, 'max': 4812.2}
- Gateway peak queue 4 (max 4); backend peak running 2

| Check | Pass |
|---|---|
| 1_only_planned_statuses | yes |
| 2_retry_after_on_every_refusal | yes |
| 3_refusals_fast | yes |
| 4_backend_and_queue_bounded | yes |
| 5_accepted_keep_deadline | yes |
| 6_no_capacity_wasted | yes |

**PASSED**
