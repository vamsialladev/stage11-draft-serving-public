# Commit map: before and after the email rewrite (2026-11-27)

> Every commit was rewritten once, before the first push, to replace the private author and committer email with the
> GitHub noreply address (GitHub declined the push otherwise; the owner approved the rewrite). No file changed: every
> tree is identical. Run manifests now cite the new hash in `stage11_commit` and keep the old one in
> `stage11_commit_before_email_rewrite` (`scripts/apply_commit_map.py`). Machine-readable: `docs/commit-map.json`.

| Old | New | Date | Subject |
|---|---|---|---|
| `7f9db586b813` | `1d9a1444fe14` | 2026-11-25 | docs: Stage 11 brief, metrics audit, root causes, draft targets and plan |
| `b712ea02dfbc` | `1f1cd2067fdb` | 2026-11-25 | docs: M1.5 decisions, verification rows, plan and targets updated for the 80-case split |
| `ab2849eac089` | `6c98214d21ee` | 2026-11-25 | test(eval): sealed files, sizes, seed, attachments, wording sample and pin can't drift |
| `dd5b2c2ec785` | `847bda685d2b` | 2026-11-25 | feat(eval): seal the comparison split, 80 held-out + 30 stress, seed [private seed] |
| `6c4d1a29b990` | `a46e1b6f360c` | 2026-11-25 | feat(pin): check the Stage 9 clone against a reviewed pin at 97f6b1f |
| `0b3be8ea6425` | `a8a627616919` | 2026-11-25 | chore: LF line endings; sealed and result files kept byte for byte |
| `72f6ddda473f` | `1f55a54487e6` | 2026-11-26 | docs: datasets and models (pinned downloads with hashes, licences), D-011, MIT licence |
| `e5986fd27b1a` | `2074598ada39` | 2026-11-26 | style: m2_report lint |
| `b9778bceab63` | `24a83fa70c60` | 2026-11-26 | data(m4): overload drill against llama-server on CPU, two runs, both flagged machine busy (100% CPU) |
| `6c4faf6d660c` | `334cd97150aa` | 2026-11-26 | feat(bench): driver for sequential, load and sweep runs, with reports |
| `77e32aabe55f` | `395bece739e7` | 2026-11-26 | fix(arms): arm B hands a template run to the API when the engine's tool fails (rule v2, tuned on dev) |
| `cc053e2d53b3` | `4536c61a556a` | 2026-11-26 | fix(scripts): run_guarded resolves a relative interpreter path on Windows |
| `4114839e7760` | `48043e8b06be` | 2026-11-26 | data(m5): arm B rule v2 mock runs on dev and validation (illustrative, machine busy) |
| `ae9ba7d44ac3` | `4871d7ff8b9c` | 2026-11-26 | feat(scripts): run_guarded waits for a quiet machine and records CPU load and power events per run |
| `e9573510cc86` | `806d47ad92b1` | 2026-11-26 | feat(scripts): pool M2 runs, flag standby overlap from ledger-anchored wall times; docs: M6b plan |
| `fcb5cd3174a5` | `96435c3dc7f2` | 2026-11-26 | docs: M2 offline build, decisions D-005 and D-006, the paid run plan |
| `4def22f4444f` | `a4074a4ab3ae` | 2026-11-26 | data(m2): arm A sealed held-out run 1, 80 cases, $0.146433 |
| `1caceec9e40d` | `a9775db06289` | 2026-11-26 | feat(gateway): keys, rate limit, bounded queue with 429/503 + Retry-After, deadlines, cancellation, traces, fallback |
| `cce63c5ffa52` | `aabd90931b83` | 2026-11-26 | data(m2): run 3b stopped by me mid-run after 66 calls ($0.028665), no result |
| `450afb523e13` | `b67ee309dcdf` | 2026-11-26 | test: timing, spend caps, preflight, guards, report folding, end-to-end mock runs |
| `6ae155de2e72` | `b6cc8935cf5d` | 2026-11-26 | feat(bench): overload drill at 3x measured capacity, six pre-declared checks |
| `3cf2bd14a71b` | `b851e3d6ca5e` | 2026-11-26 | data(m2): held-out run 2 ($0.139711); run 3 lost after its last paid call ($0.132829) |
| `3d4cdd28b1cb` | `be2d3925a636` | 2026-11-26 | feat(s11): timing, spend guard, app-path runtime, dataset checks, preflight, freeze |
| `4a62ab9f0aaf` | `cb973d849ccb` | 2026-11-26 | fix(scripts): quiet gate needs 5 minutes under 35% CPU, not 1 |
| `d81a0be0a242` | `cd17f801bf36` | 2026-11-26 | docs: arm B API-share cost estimate in the M6 brief |
| `223d26aafee3` | `d2dde3f0ce85` | 2026-11-26 | data(m2): live smoke run of arm A, 2 dev cases, $0.002725 |
| `a7331338c3dd` | `d5be10ba875b` | 2026-11-26 | feat(arms): arm A (hosted API as is) and its freeze |
| `9f6a74a8988a` | `dad499c251fa` | 2026-11-26 | docs: decisions D-007 to D-010; M6 GPU options brief (draft) |
| `e2ba1867bdf7` | `e35afa646fbf` | 2026-11-26 | feat(arms): arm B, routine templates from the engine's result, an exact cache, the API for the rest |
| `a3a150a4e84b` | `0829ca29140d` | 2026-11-27 | docs: M2 report skeleton (no draft within 6 s), M6 GPU decision memo, verification rows, handoff |
| `71bf2f407e67` | `2a7b81bd45db` | 2026-11-27 | docs: session handoff for the M2 pause (spend, results, flagged run 3c, runs left, M6 approval) |
| `cd6bcb8b07e9` | `6145f12128ad` | 2026-11-27 | Merge branch 'docs/m2-report-m6-memo' |
| `c18664a90bbf` | `6468302d9869` | 2026-11-27 | Merge branch 'docs/session-handoff': M2 pause handoff |
| `b50a6e4a5f2b` | `6a2556653738` | 2026-11-27 | ci: GitHub Actions (lint and tests with the pinned Stage 9 clone, secret scan, local links, dependency audit) |
| `90b1f25e9129` | `6fb401a9fd63` | 2026-11-27 | data(m2): held-out run 3c (flagged, kept), its clean re-run, and the 5-case standby re-run; spend log |
