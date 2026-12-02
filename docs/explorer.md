# Serving Decision Explorer: how it's built

A small Streamlit app over Stage 11's stored results. Simulated engagement, synthetic data. It calls no model, reads
no key, sends nothing anywhere and has no analytics.

Live on Streamlit Community Cloud: <https://stage11-serving-explorer.streamlit.app/> (repository `main`, main file
`explorer/streamlit_app.py`, Python 3.12, no secrets). It sleeps when idle and takes about 30 seconds to wake.
Community Cloud's own page around the app is the host's, not this repo's.

## What it shows

| Input | Choices |
|---|---|
| Properties | 2, 20 or 100 (the cost model's fleets), or any number from 1 to 500 |
| Serving option | Templates + API (arm B), API only (arm A), self-hosted Qwen3-8B on one L4 or one L40S (arm C) |
| Traffic pattern | Steady, bursts, or the busiest hour at 100 properties with one or two workers |
| Self-hosted only | GPU on for support hours or around the clock; capacity as measured (one case at a time) or the upper bound |

For each choice: cost per case, cost per month, p50 and p95 time to a checked draft, case success, false approvals,
the 90% quality rule, and a recommendation in plain English.

## Where each number comes from

| Shown | Source | Kind |
|---|---|---|
| Arms A and B: cost per case, steady p50 / p95, case success, false approvals, draft rate | `results/compare/a-vs-b-heldout.json` (sealed held-out split, three paired runs) | Measured |
| Arms A and B under bursts and the busiest hour | `results/live/live-{a,b}-burst-*`, `live-{a,b}-group-w1/w2` summaries | Measured (time only; load runs aren't scored) |
| Arm C: p50 / p95, case success, false approvals, draft rate | `results/live/live-c2-dev-1`, `live-c2-l40s-dev-1` summaries (dev cases) | Measured |
| Arm C under bursts or the busiest hour | none | **Not measured**, and shown that way |
| Cases per GPU-hour | the dev run's attempts and the raw load (`results/gpu/m6-c2-raw-1`, `m6x-c2-l40s-raw-2`), read by the cost model's own code | Measured |
| Cases a month, busiest hour, GPU hours, GPU prices | `scripts/serving_cost_model.py` assumptions; prices from the arm C reports | Assumption |
| GPU bill, cost per case for arm C, monthly costs, break-even | the published cost model's functions, imported, not copied | Projection |

The GPU arithmetic is `scripts/serving_cost_model.py` itself, so the explorer reproduces the report's rows (for
example $795.70 a month and 1,407× the API for one L40S around the clock at 2 properties). Custom fleet sizes scale
the cost model's per-property rate.

## Why the 90% rule appears for every option

The rule (draft on at least 90% of the dev cases, D-019 and D-021) was fixed for the self-hosted arm before any of
its results. Arm C failed it on both GPUs (80% and 85%), so it never ran on the sealed split. Arms A and B are shown
against the same bar on their sealed runs, and the page says so.

## How the numbers are checked (`explorer/tests/`)

- `test_trace.py`: for every input combination, every number in every line (label, value and note) must be one of
  that line's figures. Each measured figure is read again from its file with the test's own code (GPU capacity is
  recomputed from the raw run files), and each assumption must appear word for word in the file it cites. Planting an
  uncited number or changing one measured value makes it fail; that was checked before the first release.
- `test_model.py`: the formatters, the fleets, the GPU projection against the cost model's table and the report,
  the break-even, and each option's verdict.
- `test_app.py`: the page rendered with Streamlit's AppTest for every option and traffic pattern, showing exactly the
  model's lines. Prose written into the page has no digits of its own, and the app imports only Streamlit and the
  standard library.

CI runs them in their own job with the app's own requirements (`explorer/requirements.txt`), which is what
Streamlit Community Cloud installs.

## Limits

- Monthly costs are projections from stated volumes and list prices; nothing here is a measured saving.
- Arm C's numbers are from 20 dev cases, not the sealed split; arms A and B are from the sealed split.
- Bursts and the busiest hour measure time only. Their quality wasn't scored.
- Rule v3 (the privacy decline, D-026) changed one route. Its single second look on the sealed split (78/80, 0 false
  approvals) is in `docs/m5-arm-b-report.md`; the explorer shows the three-run comparison.
