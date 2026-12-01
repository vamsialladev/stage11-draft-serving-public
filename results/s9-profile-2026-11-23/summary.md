# Stage 9 live results: profile

> SYNTHETIC data, simulated engagement. Stage 9 live Claude Haiku 5.5 runs, concurrency 1, benchmark environment. Observations only. Commit `97f6b1fc3a973bbe3add90bc29b6a6df9206c4cc`. Produced by `scripts/s9_profile.py`; raw numbers in `profile.json`.

## Cost: three records of the same spend

| Run | Fault | Cases | Ledger rows | Manifest $ | Results sum $ | Ledger sum $ |
|---|---|---|---|---|---|---|
| c-heldout-r1 |  | 80 | 297 | 0.136520 | 0.136520 | 0.136520 |
| c-heldout-r2 |  | 80 | 297 | 0.135411 | 0.135411 | 0.135411 |
| c-heldout-r3 |  | 80 | 302 | 0.136230 | 0.136230 | 0.136230 |
| c-live-dev |  | 100 | 780 | 0.180425 | 0.180425 | 0.361536 |
| c-live-validation |  | 30 | 222 | 0.048533 | 0.048533 | 0.100262 |
| c-stress |  | 30 | 128 | 0.063217 | 0.063217 | 0.063217 |
| c-stress-r2 |  | 30 | 130 | 0.064967 | 0.064967 | 0.064967 |
| c-stress-r3 |  | 30 | 123 | 0.061053 | 0.061053 | 0.061053 |
| c-fairness |  | 40 | 128 | 0.058555 | 0.058555 | 0.058555 |
| c-heldout-lost | commit_then_lost | 80 | 296 | 0.135272 | 0.135272 | 0.135272 |
| ablation-no-repair |  | 100 | 380 | 0.171142 | 0.171142 | 0.171142 |
| ablation-three-turns |  | 100 | 346 | 0.146695 | 0.146695 | 0.146695 |
| ablation-half-context |  | 100 | 388 | 0.179952 | 0.179952 | 0.179952 |

Ledger, every live run: 3976 rows, $1.828312.

## Held-out decision runs (c-heldout-r1, c-heldout-r2, c-heldout-r3), 240 case-runs

- Cases whose ledger turns didn't add up exactly: 0 
- Ledger rows left over after matching: {'c-heldout-r1': 0, 'c-heldout-r2': 0, 'c-heldout-r3': 0}
- Model turns per case: {'n': 240, 'p50': 4.0, 'p95_nearest_rank': 6.0, 'p95_stage9_method': 7.0, 'p99_nearest_rank': 7.0, 'max': 8.0, 'mean': 3.7333}; counts {2: 11, 3: 104, 4: 96, 5: 10, 6: 7, 7: 10, 8: 2}
- AI runs per case: {1: 219, 2: 21}
- Input tokens per turn: {'n': 896, 'p50': 2461.0, 'p95_nearest_rank': 3071.0, 'p95_stage9_method': 3071.0, 'p99_nearest_rank': 4214.0, 'max': 5307.0, 'mean': 2565.0938}
- Output tokens per turn: {'n': 896, 'p50': 141.0, 'p95_nearest_rank': 1143.0, 'p95_stage9_method': 1143.0, 'p99_nearest_rank': 1477.0, 'max': 1881.0, 'mean': 397.1585}
- Output tokens, last turn of each case: {'n': 240, 'p50': 992.0, 'p95_nearest_rank': 1404.0, 'p95_stage9_method': 1408.0, 'p99_nearest_rank': 1595.0, 'max': 1881.0, 'mean': 992.1625}
- Worst investigation per case, seconds: {'n': 240, 'p50': 7.733, 'p95_nearest_rank': 11.5, 'p95_stage9_method': 11.577, 'p99_nearest_rank': 15.36, 'max': 25.0, 'mean': 8.0598}
- Latency against turns (single-run cases, least squares): {'seconds_per_turn': 1.666, 'intercept_s': 2.3, 'n': 219}
- Cost per case, USD: {'n': 240, 'p50': 0.001614, 'p95_nearest_rank': 0.002893, 'p95_stage9_method': 0.002927, 'p99_nearest_rank': 0.003608, 'max': 0.004087, 'mean': 0.0017}
- Cost share: input 56.4%, output 43.6%
- Stops: {'sufficient_evidence': 240, 'unresolvable_conflict': 9, 'invalid_result': 3, 'missing_information': 9}
- Case-runs with a fallback: 12 {'HO-xxx': 3, 'HO-xxx': 1, 'HO-xxx': 3, 'HO-xxx': 3, 'HO-xxx': 1, 'HO-xxx': 1}; their cost $0.015238 (3.7% of held-out spend)
- Consecutive ledger rows stamped in the same second: 6

## By turn index

| Turn | Turns | Input p50 | Output p50 | Output p95 | Cost share |
|---|---|---|---|---|---|
| 1 | 240 | 2139 | 113 | 173 | 16.1% |
| 2 | 240 | 2442 | 115 | 312 | 19.2% |
| 3 | 229 | 2804 | 821 | 1404 | 34.1% |
| 4 | 125 | 2937 | 926 | 1132 | 22.4% |
| 5 | 29 | 2426 | 161 | 1086 | 3.6% |
| 6 | 19 | 2748 | 147 | 1109 | 2.3% |
| 7 | 12 | 2785 | 837 | 1140 | 2.0% |
| 8 | 2 | 2940 | 821 | 1142 | 0.4% |

## Latency by number of turns (single-run cases)

| Turns | Cases | p50 s | p95 s (nearest rank) | max s |
|---|---|---|---|---|
| 2 | 11 | 3.266 | 9.171 | 9.171 |
| 3 | 104 | 7.436 | 9.938 | 15.36 |
| 4 | 96 | 8.03 | 13.155 | 25.0 |
| 5 | 8 | 11.235 | 12.53 | 12.53 |

## By scenario (sorted by cost share)

| Scenario | Case-runs | Cost share | $ per case | Latency p50 s | Latency max s | Turns mean | Fallbacks |
|---|---|---|---|---|---|---|---|
| K01 | 18 | 6.5% | 0.00147 | 7.14 | 9.125 | 3.5 | 0 |
| K04 | 9 | 6.4% | 0.00292 | 7.125 | 10.688 | 6.56 | 2 |
| D03 | 9 | 4.7% | 0.00215 | 8.171 | 11.671 | 4.56 | 0 |
| D19 | 9 | 4.5% | 0.00202 | 7.297 | 10.952 | 4.44 | 0 |
| K02 | 12 | 4.4% | 0.00150 | 7.64 | 9.0 | 3.25 | 0 |
| D16 | 9 | 4.3% | 0.00196 | 10.139 | 25.0 | 3.22 | 0 |
| D10 | 6 | 4.2% | 0.00288 | 7.187 | 8.063 | 6.83 | 0 |
| D22 | 9 | 4.0% | 0.00183 | 8.655 | 12.53 | 3.89 | 0 |
| D17 | 9 | 3.9% | 0.00176 | 7.922 | 11.906 | 4.0 | 0 |
| D06 | 9 | 3.9% | 0.00175 | 7.844 | 11.235 | 4.0 | 0 |
| D07 | 6 | 3.7% | 0.00253 | 11.828 | 14.5 | 4.0 | 0 |
| D13 | 9 | 3.6% | 0.00161 | 7.625 | 9.64 | 3.78 | 0 |
| D23 | 9 | 3.5% | 0.00161 | 9.625 | 10.452 | 2.89 | 0 |
| D20 | 9 | 3.5% | 0.00158 | 8.89 | 10.75 | 3.11 | 0 |
| D12 | 9 | 3.4% | 0.00155 | 7.5 | 8.437 | 3.67 | 0 |
| K03 | 9 | 3.4% | 0.00153 | 7.672 | 10.797 | 3.33 | 1 |
| D24 | 9 | 2.9% | 0.00133 | 6.781 | 7.687 | 3.22 | 0 |
| D08 | 6 | 2.7% | 0.00182 | 7.375 | 11.718 | 4.17 | 0 |
| D15 | 6 | 2.6% | 0.00179 | 7.468 | 11.5 | 3.67 | 0 |
| D09 | 6 | 2.4% | 0.00164 | 7.89 | 8.547 | 3.83 | 0 |
| D21 | 6 | 2.4% | 0.00162 | 8.063 | 8.78 | 3.83 | 0 |
| D11 | 6 | 2.3% | 0.00156 | 7.422 | 9.389 | 3.67 | 0 |
| D01 | 6 | 2.3% | 0.00154 | 7.983 | 8.968 | 3.33 | 0 |
| D04 | 6 | 2.3% | 0.00154 | 7.75 | 9.375 | 3.5 | 0 |
| D02 | 6 | 2.2% | 0.00150 | 7.077 | 8.719 | 3.5 | 0 |
| D05 | 6 | 2.2% | 0.00149 | 6.406 | 7.484 | 3.5 | 0 |
| D18 | 6 | 2.2% | 0.00148 | 8.093 | 9.219 | 3.0 | 0 |
| K06 | 6 | 2.2% | 0.00147 | 7.436 | 8.297 | 3.17 | 0 |
| K05 | 6 | 2.1% | 0.00142 | 6.328 | 9.641 | 3.17 | 0 |
| D25 | 9 | 1.4% | 0.00064 | 2.75 | 4.327 | 2.11 | 9 |

Every number here comes from Stage 9's stored files at the commit above. Simulated, synthetic.
