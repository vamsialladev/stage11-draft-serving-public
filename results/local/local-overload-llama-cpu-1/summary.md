# Overload drill local-overload-llama-cpu-1

> Local backend at http://127.0.0.1:18181: behaviour only, never capacity numbers. Simulated engagement, synthetic data.

- Capacity (closed loop at 2): 0.3396 completions/s (6/6 ok in 17.668 s)
- Overload: 3.0x = 1.019 requests/s for 120 s: 104 requests
- Statuses: {200: 14, 504: 4, 503: 86}
- Goodput 0.0667/s = 0.1963 of capacity
- Refusal latency ms: {'n': 86, 'p50': 21.4, 'p95': 101.0, 'p99': 413.2, 'max': 413.2}
- Accepted latency ms: {'n': 14, 'p50': 32464.7, 'p95': 53351.2, 'p99': 53351.2, 'max': 53351.2}
- Gateway peak queue 4 (max 4); backend peak running not observable

| Check | Pass |
|---|---|
| 1_only_planned_statuses | yes |
| 2_retry_after_on_every_refusal | yes |
| 3_refusals_fast | yes |
| 4_backend_and_queue_bounded | yes |
| 5_accepted_keep_deadline | yes |
| 6_no_capacity_wasted | **no** |

**FAILED**
