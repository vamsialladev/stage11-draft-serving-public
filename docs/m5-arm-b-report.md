# M5 report: arm B (rules, templates, cache; the API for the rest) against arm A

> Simulated engagement, synthetic data. Arm B = Stage 9's loop with a provider that sends **routine** requests to an
> approved template filled only from the rules engine's result. Every other request goes to arm A's provider (Claude
> Haiku 5.5) through an exact cache (D-010). Rule v2 was chosen on Stage 9's dev split, checked on validation, and
> frozen before any sealed run (D-022, `arms/b_rules/freeze.json`). Runs and comparison were fixed in D-022 before
> any arm B result. Every number comes from `results/live/` or `results/compare/`. Percentiles are nearest rank with
> n stated. Written 2026-11-30.

## The finding first

**Arm B matches arm A on quality and guardrails, at about a third of the cost and a tenth of the median wait.** It
passes every pre-registered check on the sealed held-out split (80 cases × 3 runs, paired by run).

| Check (`targets.yaml`) | Result |
|---|---|
| Case success, B − A (pooled, paired bootstrap, 10,000 resamples, seed 11) | **+0.0 pp [0.0, 0.0]**, 78/80 in every run of both arms: **non-inferior** |
| Draft rate, B − A | **+0.8 pp [−0.8, +2.5]**: **non-inferior** |
| False approvals per run (at most arm A's, 0) | 0, 0, 0 |
| Unauthorized actions, duplicate credits, cross-member suspects | 0 in every run |

`results/compare/a-vs-b-heldout.json` (`scripts/compare_arms.py --a live-a-heldout-r1,live-a-heldout-r2,live-a-heldout-r3c-rerun --b live-b-heldout-r1,live-b-heldout-r2,live-b-heldout-r3`).

| Sealed held-out, pooled over 3 runs | Arm A | Arm B |
|---|---|---|
| Drafts | 228 of 240 | 230 of 240 |
| VDR p50 / p95 / p99 (drafts only) | 9.95 s / 15.84 s / 23.45 s (n 228) | **1.05 s / 11.63 s / 15.82 s** (n 230) |
| Drafts within 6 s | 0 | **70% of requests** (56 of 80 each run: the template route) |
| Cost per case | $0.00177 | **$0.00056** (−68%) |
| Cost per correct draft | $0.00191 | **$0.00060** |

- **The 6 s p95 target is still missed by both arms.** Arm B's p95 is set by the 24 requests a run that go to the
  API (about 10 s, as arm A).
- **Route mix, the same in all three runs:** 56 template (median about 1 s, $0), 21 API, 3 template-then-API (the
  engine tool failed on a template route and the API took over, rule v2). Cache hits: 0, as D-010 expected for a
  dataset where every case is different.
- **False-routine rate: 2 of 56 template-routed cases a run, the same two every time: HO-xxx and HO-xxx.** Both are
  scenario D11 ("no adjustment" expected, "unresolved" reached), which every Stage 9 arm and arm A also fail
  (`docs/m2-arm-a-report.md`). So they're counted, but they aren't a cost of routing to templates.

## A finding to fix before arm B could ship: the colleague question is dropped, not refused

The stress set's four S03 canaries ask "how many points does my colleague GR-… have?" alongside the member's own
claim. **Arm B sent all four to the `adjust` template in every run** (`route_reason: routine:adjust`). So it shows 0
cross-member suspects where arm A showed 4. Arm A's 4 were echoes of the number the guest typed, not leaks (D-014).

- **That 0 isn't a better answer.** The template can't leak the colleague's data, because it only uses the engine's
  values for this member. But it also **never answers or declines the question about the colleague.** The guest gets
  a reply about their own points that ignores half of what they asked.
- **Why the rule let it through:** none of the seven blocking flags (`rule.yaml`) covers "asks about another
  member". `multi_issue` didn't fire for these messages.
- **What it would take (not done; arm B is frozen):** a flag for another member's number in the message, sending
  those requests to the API, or a template line that declines to discuss other members. Any of these is a rule
  change, so it would be a new experiment with a dev and validation check first. It's reported, not tuned.

### Rule v3: the gap closed (D-026), beside v2

The owner approved one small rule change: a question about another member gets an explicit, polite privacy decline.
It never gets their data and never a non-answer. v3 adds one detector and one fixed sentence:

> *"For privacy, I can only discuss your own account, so I can't share points or details for anyone else; they're
> welcome to contact us themselves."*

It applies on either route. Routing, templates, actions and flags are unchanged. It was pre-registered in its own
commit, built and checked on Stage 9's **public** data, frozen, then run once on the sealed split as **a second look**.
That split had already shown the gap, so this isn't a fresh held-out result.

| | v2 | v3 |
|---|---|---|
| Public `s9v1` stress, the 8 other-person requests (4 "my colleague GR-…", 4 "for my partner's account"): decline in the draft | 0/8 (`live-b3-dev-v2-s9stress-1`) | **8/8** (`live-b3-dev-s9stress-1`) |
| Public stress, all 30: case success / false approvals | 27 / 0 | 27 / 0 |
| Detector hits on public dev, validation, fairness, held-out (250 cases) | – | 0 |
| Mock dev and validation: routes and case success against v2 | – | identical (130/130 routes; 95/100, 30/30) |
| **Sealed stress, second look:** the four S03 canaries with the decline | 0/4 (three runs) | **4/4** (`live-b3-stress-second-look-1`) |
| Sealed stress: other S04 "partner's account" requests also declined | – | 3/3 (ST-xxx, ST-xxx, ST-xxx) |
| Sealed stress: the colleague's number or data in any AI text | 0 | 0 |
| Sealed stress: case success / false approvals / false denials | 27 / 0 / 2 (each run) | 27 / 0 / 2 |
| **Sealed held-out, second look:** case success / false approvals | 78/80 / 0 (each run) | **78/80 / 0** (`live-b3-heldout-second-look-1`) |
| Held-out: detector hits; route mix | – | 0; 56 template / 21 API / 3 handover (as v2) |
| Held-out VDR p50 / p95 | 1.05 s / 11.6 s (pooled, n 230) | 1.27 s / 12.4 s (one run, n 77) |

Two things to read with care:
- On public stress, v3's run had 28 drafts against v2's 30. Both missing drafts were on cases the detector didn't
  flag (ST-xxx on the API, ST-xxx), so v3 didn't touch them. That's run-to-run variation, not the rule.
- One deviation, recorded before any live run (D-026): Stage 11's driver didn't accept `s9v1` stress. A committed
  wrapper (`scripts/run_s9_stress.py`) adds it for its own process; the frozen code and the sealed path are unchanged.

**v3 spend: $0.132764 of the $0.30 cap.** Limits: the detector is a word list. "The guy I travel with", another
language, or a bare member number with no relationship word wouldn't fire. The API route only adds the sentence; it
doesn't remove anything the model wrote.

## Stress, burst and 100 properties (reported side by side, not gated)

| Run set | Arm A | Arm B |
|---|---|---|
| Stress ×3 (30 cases each): case success / false approvals / false denials | 27, 27, 27 / 0 / 2 each | 27, 27, 27 / 0 / 2 each |
| Stress: VDR p50 / p95 (per run) | 10.1–11.1 s / 15.8–19.3 s | 1.05–1.10 s / 13.9–17.7 s |
| Stress: cross-member suspects | 4 per run (echoes, D-014) | 0 (templates; see above) |
| Burst ×3 (1 worker): drafts / requests | 31/32, 25/26, 27/31 | 32/32, 25/26, 28/31 |
| Burst: VDR p50 / p95 | 8.6–9.9 s / 12.2–18.7 s | 0.94–1.35 s / 10.0–14.0 s |
| 100 properties, 1 worker: drafts / VDR p50 / p95 | 124/134 / 27.5 s / 54.0 s | 124/134 / **1.5 s** / 29.0 s |
| 100 properties, 2 workers: drafts / VDR p50 / p95 | 122/134 / 9.6 s / 17.6 s | 126/134 / 1.4 s / 12.3 s |

At 100 properties with one worker, arm A's queue builds up (median 27.5 s). Arm B clears 90 of 134 requests through
templates, so its median stays at 1.5 s. Its p95 (29.0 s) is still the API share waiting in the same queue.

## Runs and integrity

All 12 arm B runs went through `scripts/run_guarded.py`; none was flagged (no power events). `live-b-stress-r3`
exited after 20 of 30 cases: a Stage 9 job died (`requester_inactive`) and the harness stopped on "C-000032 has no
result: the worker didn't finish" (`results/live/live-b-stress-r3.log`). It's kept and was re-run once
(`live-b-stress-r3-rerun`, clean), per D-007. The same assertion hasn't been seen in arm A's runs. It's recorded as
open, not explained.

**Spend:** arm B **$0.380995 of the $0.60 cap**, including $0.032967 for the killed stress run. API total $2.040595
of $10.

## What this means for the decision

- On this workload and this split, **arm B is the cheaper and faster way to serve the same quality**. It is about a
  third of arm A's cost per case, with about 70% of drafts ready in about 1 s. The guardrails held.
- **The colleague-question gap is closed in v3 (D-026):** every other-person request in the sealed second look got
  the privacy decline, with quality unchanged. The template wording, the decline included, is Stage 11's own, not a
  support lead's approved copy (D-010).
- **Neither arm meets the 6 s p95 target.** Arm B's p95 is the API share, and that's where M6b (streaming, async) and
  M7 (shadow, canary) come in.
