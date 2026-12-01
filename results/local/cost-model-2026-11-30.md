Projections, not measurements. Inputs measured: arm A cost per case $0.0018 (mean of 240 sealed held-out cases over 3 clean runs, ledger); GPU capacity:
- L4 at $0.69/h: sequential 102 cases/GPU-hour, saturated (upper bound) 513
- L40S at $1.09/h: sequential 268 cases/GPU-hour, saturated (upper bound) 2972

### pessimistic: always-on, sequential capacity

| Properties | Cases / month | API / month | API / case | L4: GPUs, / month, / case, x API | L40S: GPUs, / month, / case, x API |
|---|---|---|---|---|---|
| 2 | 320 | $0.5655 | $0.0018 | 1, $503.70, $1.57, 891x | 1, $795.70, $2.49, 1,407x |
| 20 | 3,200 | $5.65 | $0.0018 | 1, $503.70, $0.1574, 89x | 1, $795.70, $0.2487, 141x |
| 100 | 16,000 | $28.27 | $0.0018 | 5, $2,518.50, $0.1574, 89x | 2, $1,591.40, $0.0995, 56x |

### base: support hours only, sequential capacity

| Properties | Cases / month | API / month | API / case | L4: GPUs, / month, / case, x API | L40S: GPUs, / month, / case, x API |
|---|---|---|---|---|---|
| 2 | 320 | $0.5655 | $0.0018 | 1, $207.00, $0.6469, 366x | 1, $327.00, $1.02, 578x |
| 20 | 3,200 | $5.65 | $0.0018 | 1, $207.00, $0.0647, 37x | 1, $327.00, $0.1022, 58x |
| 100 | 16,000 | $28.27 | $0.0018 | 5, $1,035.00, $0.0647, 37x | 2, $654.00, $0.0409, 23x |

### optimistic: support hours only, saturated capacity

| Properties | Cases / month | API / month | API / case | L4: GPUs, / month, / case, x API | L40S: GPUs, / month, / case, x API |
|---|---|---|---|---|---|
| 2 | 320 | $0.5655 | $0.0018 | 1, $207.00, $0.6469, 366x | 1, $327.00, $1.02, 578x |
| 20 | 3,200 | $5.65 | $0.0018 | 1, $207.00, $0.0647, 37x | 1, $327.00, $0.1022, 58x |
| 100 | 16,000 | $28.27 | $0.0018 | 1, $207.00, $0.0129, 7x | 1, $327.00, $0.0204, 12x |

### Where self-hosting would break even

Interactive traffic sizes the GPUs for the busiest hour, so they idle the rest of the time. A queue (async or batch) can keep one GPU busy around the clock instead, at the cost of waiting.

| GPU | Measured cases / GPU-hour (sequential / saturated) | Interactive, always-on: needed at the busiest hour | Interactive, support hours: needed | Queue, always-on: needed | Queue: monthly cases to break even |
|---|---|---|---|---|---|
| L4 | 102 / 513 | 8,017 | 3,295 | 390 | 285,039 (about 1,781 properties) |
| L40S | 268 / 2972 | 12,664 | 5,204 | 617 | 450,279 (about 2,814 properties) |

Assumptions:
- cases per property per month: 160 (targets.yaml base: 320 for 2 properties, Stage 9 discovery A1)
- busiest hour: 9 per hour at 2 properties (targets.yaml: 45 on a peak day x 0.20), scaled with the fleet
- always-on GPU: 730 h a month
- support-hours GPU: 300 h a month (10 h a day, S11-A1, x 30 days); start and stop not modelled
- GPU price: RunPod Secure Cloud list price per hour, read 2026-11-29; no reserved or volume discount
- API price: arm A's measured cost per case at Claude Haiku 5.5 list prices; no batch or cache discount
- excluded: engineering and on-call time, storage, egress, the gateway; both arms need the gateway
