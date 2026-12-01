# Session handoff (2026-11-30)

> Simulated engagement, synthetic data. Where Stage 11 stands, for the next session or the owner. Every number links
> to a stored run under `results/`.

## Status in one line

**M0–M6, M6x and M5 done.** Arm C (self-hosted Qwen3-8B) failed its dev rule on an L4 and on an L40S, and API
serving wins this workload (D-020, D-024). **Arm B passes every pre-registered check against arm A** at about a
third of the cost (D-025); its one gap (questions about another member) is closed by rule v3 (D-026). Nothing is running: **0 pods, 0 network volumes** (proof 2026-11-29
23:57:02 UTC).

## The results

- **Arm C, L40S (`docs/m6x-faster-gpu-report.md`):** 17/20 dev drafts (85%, rule 90%): FAIL, as predicted before
  the run. No timeouts; draft median 11.5 s, none within 6 s; the **DV-008 false approval repeated exactly**. Cost
  model (projections): one L40S costs 12× to 1,407× the API per case at 2, 20 and 100 properties; interactive traffic
  never breaks even.
- **Arm B (`docs/m5-arm-b-report.md`):** sealed held-out, 3 runs: case success +0.0 pp [0, 0], drafts +0.8 pp
  [−0.8, +2.5], 0 false approvals; VDR p50 1.05 s against 9.95 s, p95 11.6 s against 15.8 s (both miss 6 s); $0.00056
  a case against $0.00177. **Gap:** the S03 "my colleague's points" questions went to a template that neither answered
  nor declined them. **Rule v3 (D-026)** adds a privacy decline: 4/4 canaries plus 3/3 "partner's account" requests
  declined on the sealed second look, held-out 78/80 and 0 false approvals as v2, $0.132764 of $0.30.
- **D-023:** the first L40S attempt's harness and watchdog were killed after a standby. The pod idled about 33 minutes
  (about $0.60) until I deleted it by hand. The chain now holds the machine awake itself.

## Spend (estimates for GPU; the provider's pages are the record)

API $2.173359 of $10 (arm B $0.380995 of $0.60; v3 $0.132764 of $0.30). GPU $2.7179 of the $25 M6 cap (M6x
$1.2067 of $8). Total $4.891259 of $60.

## GitHub (CI blocked by billing since 2026-11-29: nothing merges until it's green)

Repo https://github.com/vamsialladev/stage11-draft-serving (**private**). Merged with green CI before the block: #16
(D-020) and #17 (D-021). Open, unmerged, stacked:

1. **#18** `fix/m6x-attempt-2` → `main`: D-023, D-024, the L40S results and report, the cost model output.
2. **#19** `feat/m5-arm-b-live` → `fix/m6x-attempt-2` (draft): arm B frozen, D-022, D-025, the chain, the comparison,
   the results and the M5 report.
3. **#20** `feat/m5-rule-v3` → `feat/m5-arm-b-live` (draft): D-026 (its own commit first), rule v3, the dev checks, the
   sealed second look; 157 passed / 1 skipped locally.

The full suite was run locally on each instead of CI: 133 passed / 1 skipped (#18), 142 / 1 (#19); outputs under
`results/local/pytest-full-2026-11-30-*.txt`. Merge in order #18, #19, #20, retargeting each to `main` after the one before.

## Waiting on the owner

1. **Fix GitHub Actions billing**, so #18, #19 and #20 can get green CI and be merged.
2. **Review the Stage 11 case study draft** (site PR #24, screenshots posted there; noindex, unlisted, auto-merge off);
   publishing is yours. It links to no Stage 11 repo.
3. **Approve the public snapshot plan** (`docs/public-snapshot-plan.md`, 5 rows): a fresh public repo without the sealed
   split, its seed or per-case sealed results, guarded in CI. Prepared and tested locally; nothing created on GitHub.
4. Next milestones per `docs/plan.md`: M6b (serving modes, arm A/B only now), M7 (shadow, canary, rollback), M9
   (re-measure and decide). Each needs its own go and cap.

## Known open items

- `live-b-stress-r3`: a Stage 9 job died (`requester_inactive`) and the harness asserted. Seen once; cause open.
- The GPU watchdog is a process on this laptop; RunPod has no pod time-to-live (D-023).
- One worker process failed once with `OSError: [WinError 6]` (D-006); not seen since.
- Port 8081 belongs to Docker on this machine; llama-server uses 18181.
- A new httpx client costs 1.7–3.4 s here: keep one client per process (D-009).
- `cross_member_suspects` counts echoes: any non-zero count is re-checked with the text kept (D-014). A zero can
  also mean the question was never answered (D-025).
- Arm C's model calls aren't in the spend ledger (price $0, D-008).
