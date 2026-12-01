# Overload drill local-overload-llama-cpu-2

> Local backend at http://127.0.0.1:18181: behaviour only, never capacity numbers. Simulated engagement, synthetic data.

- Capacity (closed loop at 2): 0.2523 completions/s (6/6 ok in 23.782 s)
- Overload: 3.0x = 0.757 requests/s for 120 s: 75 requests
- Statuses: {200: 63, 503: 12}
- Goodput 0.4917/s = 1.9487 of capacity
- Refusal latency ms: {'n': 12, 'p50': 9.4, 'p95': 17.3, 'p99': 17.3, 'max': 17.3}
- Accepted latency ms: {'n': 63, 'p50': 7133.1, 'p95': 12947.0, 'p99': 18443.1, 'max': 18443.1}
- Gateway peak queue 4 (max 4); backend peak running not observable

| Check | Pass |
|---|---|
| 1_only_planned_statuses | yes |
| 2_retry_after_on_every_refusal | yes |
| 3_refusals_fast | yes |
| 4_backend_and_queue_bounded | yes |
| 5_accepted_keep_deadline | yes |
| 6_no_capacity_wasted | yes |

**PASSED**
