# Mock runs (M2 offline build)

**MOCK model (Stage 9's `RulesMockModel`), synthetic data.** These runs prove the pipeline and found harness bugs.
They say nothing about quality or real latency. Runs named `-sim-` add a SIMULATED model delay or compressed arrivals.

| Run | What it showed |
|---|---|
| `mock-smoke-seq-1`, `-2` | The whole app path runs and is timed. Retrieval ~0.9–1.3 s per request, mostly `find_members` (10 calls, 75–90 ms each): Stage 9's mock customer API, not serving |
| `mock-sim-load-burst-1` | Open-loop arrivals and queueing work (1 worker, 20× compressed arrivals, so the queue grows by design). Thread driver |
| `mock-sim-sweep-1` | **Thread driver:** parallel world builds crashed at concurrency 2 (`KeyError: 'config'`, SQLite error) |
| `mock-sim-sweep-3` to `-6` | **Thread driver:** retrieval grew with concurrency (interpreter lock), max VDR 52–215 s at 8. Superseded (D-006). The no-draft cases (DV-033, DV-050, DV-087) are the mock model's own stops, the same in every run |
| `mock-sim-sweep-proc-1` | Process driver: one worker failed once with `OSError: [WinError 6]` (not repeated; open in D-006) |
| `mock-sim-sweep-proc-2` | Process driver: clean to concurrency 4; one read 199 → 220 → 480 ms at 1 / 2 / 4 workers: about 2 is this laptop's clean limit |

Details and commands: `docs/verification-log.md`, M2.
