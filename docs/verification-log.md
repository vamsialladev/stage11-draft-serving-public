# Verification log

Every check run, with the command, date and result. Newest first. Results are copied from real runs; nothing here is
predicted. Simulated engagement, synthetic data.

## Public repo published (2026-12-01, owner-approved)

| # | Check | Command | Result |
|---|---|---|---|
| 134 | The five missing standard files | `SECURITY.md`, `CHANGELOG.md`, `Dockerfile` (+ `.dockerignore`, `docker.yml`), `docs/ARCHITECTURE.md`, `docs/VIDEO_SCRIPT.md`; full private suite | 157 passed, 1 skipped (`results/local/pytest-full-2026-11-30-public-gaps.txt`); ruff clean |
| 135 | Release export | `export_public.py --out ../stage11-public-release` | Commit `b208411`, 481 files, noreply author; no `eval/sealed/`, `public/` or export script |
| 136 | Pre-push, on that exact tree | `check_no_sealed.py`; a scan for the 3 real key values; `public/prepush_secret_scan.py` (gitleaks-style rules, self-tested 3/3); links; ruff; pytest | Clean; 0 key values; 0 findings in 481 files; 0 broken links; 156 passed, 2 skipped. gitleaks not run locally (Docker Desktop didn't start; a download needs the owner's OK) |
| 137 | My own slip, fixed at once | the key-value scan wrote the 3 key values to a scratchpad file | Truncated to 0 bytes right after; never committed or sent anywhere. Later scans pass values through a pipe only |
| 138 | Repo created, security on before the push | `gh repo create … --public`; PATCH `security_and_analysis`; PUT `vulnerability-alerts` | Secret scanning and push protection enabled, Dependabot alerts 204; push protection accepted `b208411` |
| 139 | First CI on `b208411` | CI, Docker, Sealed data check | Sealed data check, tests, lint, links and audit passed. gitleaks flagged 4 lines in `eval/stage9-pin.json`, recomputed as the SHA-256 of 4 public Stage 9 files (4/4 match): known false positives (row 69). Docker failed: `/app` owned by root |
| 140 | Tag `v1.0.0` | `git push origin v1.0.0` | First declined (GH007: the tagger email was private); re-created with the noreply identity and pushed |
| 141 | Fix commit `1d2c23e` (v1.0.1) | Dockerfile `/app` ownership; the 4 fingerprints in `.gitleaksignore`; guard and secret scan again | **All three workflows green**: CI (4 jobs), Docker (image built, tests inside), Sealed data check |
| 142 | Cleanup, listed before deleting (owner-approved) | – | (1) `C:\projects\project1\stage11-draft-serving-public`: the incomplete first export from 2026-11-30, no git, never published; delete now. (2) `C:\projects\project1\site-review-shots`: local worktree of the site's `review/stage11-screenshots` branch; delete now, since the images are served from GitHub. (3) The branch `review/stage11-screenshots` on GitHub: it serves the screenshots on site PR #24, so delete it once that review is done |

## Public snapshot, prepared and not published (2026-11-30, `docs/public-snapshot-plan.md`)

| # | Check | Command | Result |
|---|---|---|---|
| 128 | Case study screenshots | Playwright full page at 1280 and 360 px from the site PR branch, served locally | Posted on site PR #24 from a never-merged review branch; both image links return 200 |
| 129 | Case study links | every `href` in `projects/support-draft-serving.html` | No Stage 11 repo link; only site pages, the GitHub profile and the Stage 9 case study |
| 130 | Leak paths | `git grep` for the seed, sealed case IDs, per-case files of sealed runs | Seed in 11 places (code, docs, manifests, a test); 28 sealed runs with per-case files; label statements in 3 docs |
| 131 | Export and guard | `scripts/export_public.py --out <scratch>`; `check_no_sealed.py` | 467 kept, 87 dropped, 660 fingerprints; clean; no seed anywhere; 0 broken relative links |
| 132 | The guard isn't passing for the wrong reason | all 110 sealed case lines and the 3 label files planted in a throwaway copy | 110/110 cases, both case-label files and 13/13 document labels caught (24-character fingerprints caught 105, so 16 was chosen) |
| 133 | The snapshot's own suite | `pytest -rA`; ruff; in a committed throwaway copy with the Stage 9 clone linked | 156 passed, 2 skipped (private-only, Linux bash); ruff clean; output `results/local/pytest-public-snapshot-2026-11-30.txt` |

## M5: arm B rule v3, the privacy decline (2026-11-30, D-026)

| # | Check | Command | Result |
|---|---|---|---|
| 119 | Pre-registration alone | commit `2145e81` (D-026), before any v3 code | Only `docs/decisions.md` changed |
| 120 | Detector on public data | `router.other_member` over `s9v1` dev, validation, stress, fairness, held-out | Fires on exactly ST-xxx, 012, 013, 019, 021, 024, 027, 028 (stress); 0 of the other 250 |
| 121 | v3 unit tests | `pytest tests/test_arm_b.py tests/test_arm_b_v3.py` | 31 passed: near misses don't fire; every template plus the sentence passes Stage 9's `problems_with`; API route and cache hit get the sentence |
| 122 | Dev check 2 | `bench.driver sequential --runtime mock --arm b` on `s9v1` dev and validation, against `mock-b-*-m5v2` | Routes identical 100/100 and 30/30; case success 95 and 30 as v2 |
| 123 | Driver refused `s9v1` stress (nothing spent) | `bench.driver … --split stress` | Exit 2 (split not listed); deviation recorded in D-026; wrapper `scripts/run_s9_stress.py` |
| 124 | Dev check 3 | v2 at `3d00e7c` then v3, `run_s9_stress.py … --keep-text`, guarded; `scripts/check_privacy_decline.py` | Decline 0/8 → 8/8; case success 27 = 27; false approvals 0 = 0; neither flagged |
| 125 | v3 frozen | `s11.freeze --arm b_rules --write`, then all three | 25 files; all "frozen and unchanged" |
| 126 | Sealed second look | `bench.driver sequential --dataset sealed --split stress --keep-text` and `--split heldout`, guarded | Stress: decline 7/7 flagged (4 S03 + 3 S04), no colleague data, 27/30; held-out 78/80, 0 false approvals, 0 detector hits, routes as v2; not flagged; $0.075094 |
| 127 | **Full local suite** (CI blocked) | `pytest -rA -p no:cacheprovider`; ruff; freezes | **157 passed, 1 skipped**, output `results/local/pytest-full-2026-11-30-v3.txt`; ruff clean; freezes unchanged |

## M5: arm B live, against arm A (2026-11-30, D-022, D-025)

CI is still blocked by billing; the full suite ran locally, and nothing is merged.

| # | Check | Command | Result |
|---|---|---|---|
| 113 | Arm B frozen; all three freezes | `s11.freeze --arm b_rules --write`, then each arm | 25 files; a_api, b_rules, c_selfhost "frozen and unchanged" |
| 114 | Full local suite before any arm B spend | `pytest -rA -p no:cacheprovider` on `b264f33`; ruff | 142 passed, 1 skipped; output `results/local/pytest-full-2026-11-30-m5-pre.txt`; ruff clean |
| 115 | Arm B live runs | `scripts/m5_chain.py` (detached, branch `feat/m5-arm-b-live`, clean tree) | `CHAIN EXIT 0`; 12 runs, none flagged, no power events; `live-b-stress-r3` killed (Stage 9 job `requester_inactive`, harness assertion), kept, re-run clean; $0.380995 of $0.60 |
| 116 | Paired comparison on the sealed held-out split | `compare_arms.py --a live-a-heldout-r1,…-r2,…-r3c-rerun --b live-b-heldout-r1,…-r2,…-r3` | Case success +0.0 pp [0, 0], draft rate +0.8 pp [−0.8, +2.5]: non-inferior; no guardrail breach in any pair; false-routine 2/56 a run (HO-xxx, HO-xxx, D11) |
| 117 | S03 canaries' route | `bench.report.first_investigations` on the three arm B stress runs | ST-xxx, ST-xxx, ST-xxx, ST-xxx → template `routine:adjust` in every run: no echo, and the colleague question isn't answered (D-025) |
| 118 | **Full local suite after the runs** | `pytest -rA -p no:cacheprovider`; ruff; freezes | **142 passed, 1 skipped** in 226 s, output `results/local/pytest-full-2026-11-30-m5.txt`; ruff clean; three freezes unchanged |

## M6 report, the faster-GPU experiment (2026-11-29 to 2026-11-30, D-020 to D-024)

GitHub Actions is blocked by billing for private repos since 2026-11-29 (owner). Until it's green again, the full suite
runs locally and its saved output is cited here; work stays on branches and nothing is merged.

| # | Check | Command | Result |
|---|---|---|---|
| 101 | PR #16 (M6 report as measured, D-020) | four checks | All green; merged `6cb687c` |
| 102 | Pod tool `--gpu` and the experiment cap; cost model; chain constants | `pytest tests/test_m6_pod.py tests/test_serving_cost_model.py tests/test_m6x_chain.py` | Pass: a refused create past the $8 cap writes no record; cost-model arithmetic checked by hand |
| 103 | PR #17 (D-021 pre-registration, tooling) | four checks on `9aa6357` | All green; merged `edbc3a2` before the first pod |
| 104 | L40S price and stock | `m6_pod.py estimate --gpu "NVIDIA L40S" --hours 6.5` | $1.09/h Secure Cloud, stock "Low"; worst $7.08 |
| 105 | Attempt 1 | `m6x_chain.py` (detached), session `m6x-l40s-s1` | Ready in 2 min; raw load levels 1–8 (`m6x-c2-l40s-raw-1`); chain, load and watchdog gone after standby at 23:06 UTC (WER `RADAR_PRE_LEAK_64` for python.exe at 23:05:49); no `CHAIN EXIT` |
| 106 | Orphaned pod found and deleted | `m6_pod.py down --session m6x-l40s-s1` at 23:39:17 UTC | 0 pods, 0 network volumes; $0.9287 |
| 107 | Attempt 2 fixes (D-023) | `pytest tests/test_m6x_chain.py`; `s11.freeze --arm c_selfhost` | Pass; arm C frozen and unchanged |
| 108 | Attempt 2 | `m6x_chain.py … --attempt 2` (detached, branch `fix/m6x-attempt-2` at `b809da0`) plus a guardian watching its process | Raw load complete (`m6x-c2-l40s-raw-2`, 128/128 at 32 in flight); dev `live-c2-l40s-dev-1` not flagged: 17/20 drafts, **rule FAIL**; `down`, proof 0 pods / 0 volumes at 23:57:02; $0.2780 |
| 109 | Per-case view | `scratchpad/c2_cases.py live-c2-l40s-dev-1` (Stage 9 `evaluations.scoring`) | DV-008 false approval identical to the L4 (ML-8943 4,840 + ML-9379 5,820); DV-013 false denial; DV-004, DV-013, DV-014 without drafts |
| 110 | Cost model | `serving_cost_model.py --scenarios --gpu L4=… --gpu L40S=…` | `results/local/cost-model-2026-11-30.md` |
| 111 | **Full local suite** (CI blocked) | `pytest -rA -p no:cacheprovider` on `b809da0` + results; `ruff check .`; `ruff format --check .`; `check_stage9_pin.py` | **133 passed, 1 skipped** (Linux bash only) in 86 s, output `results/local/pytest-full-2026-11-30-m6x.txt`; ruff clean; pin OK |
| 112 | No key in stored files | scan of `results/` and `docs/` for the values of all three keys | None found |

## M6 self-diagnosing pod (2026-11-29, D-017)

| # | Check | Command | Result |
|---|---|---|---|
| 86 | Does the key reach the log endpoint? | `runpodctl pod logs <made-up id>` with the restricted key (no pod) | 404 "pod not found", not 403; RunPod's API reference names `pods:read`, which the key has (Pods row "lifecycle, actions, and logs" is Read/Write; no Logs row exists) |
| 87 | Can runpodctl replace the entrypoint? | runpodctl v3.1.1 source, `internal/api/podcreate_v2.go` `ParseDockerArgs` | A JSON `--docker-args` `{"cmd":[...],"entrypoint":[...]}` becomes REST v2's `entrypoint` and `cmd` |
| 88 | Diagnostic wrapper, unit tests | `pytest tests/test_m6_diag.py tests/test_m6_pod.py` | Pass: no secret in the command or the stored record, 401 without the token, 404 outside its files, redaction, config 1's flags unchanged |
| 89 | Diagnostic wrapper, local rehearsal (Git Bash, fake `vllm` and `nvidia-smi`, $0) | `scratchpad/rehearse_bash.py fail` and `serve` | fail: log captured (`ValueError …`, `VLLM_EXIT 1`), server stayed up, 401 without the token; serve: `phase served`, smoke `SMOKE_EXIT 0`. Docker Desktop didn't start in 4 min, so not rehearsed in a container |
| 90 | PR #14 checks | four checks on `dbf99e7` | All green |
| 91 | Diagnostic session | `m6_pod.py up --config 1 --max-hours 0.3 --session m6-diag-1 --diag`, `diag-wait`, `down` | vLLM exit 1 at 2 min 19 s: max seq len 32768 needs 4.5 GiB KV cache, 3.58 GiB available (estimate 26,048). Host: driver 595.112.07, CUDA 13.2, torch cu130 sees the L4. Torn down, proof 0 pods / 0 volumes, $0.0334 |
| 92 | Saved diagnostic files hold no key | scan of every file under `results/gpu/` for both keys' values | None found |
| 93 | Arm C re-frozen with 16,384 (D-018); arm A untouched | `python -m s11.freeze --arm c_selfhost --write`, then both checks | 23 files; both "frozen and unchanged"; full fast suite and ruff pass |
| 94 | PR #14 (D-017, D-018) | four checks | All green; merged `6168534` |
| 95 | Config 1 serves | `m6_pod.py up --config 1 --max-hours 6 --session m6-c1-s3`, `wait-ready` | Ready in 2.5 min (attempt 8); without the key HTTP 401 |
| 96 | Config 1 raw load and dev | `scratchpad/m6_chain.py 1 m6-c1-s3` (detached): `m6_load.py`, then `bench.driver sequential --arm c --dataset s9v1 --split dev --cases DV-001..DV-020`, guarded | Raw: 16 tok/s one stream, ~75 max. Dev: 0/20 drafts, 54/61 turns timed out; dev rule FAIL; sealed skipped; torn down, proof clean, $0.6452 |
| 97 | Config 2 serves | `up --config 2 --max-hours 6 --session m6-c2-s1`, `wait-ready` | Ready in 2.5 min (attempt 9); without the key HTTP 401 |
| 98 | Config 2 raw load and dev | `scratchpad/m6_chain.py 2 m6-c2-s1` (detached), same steps | Raw same as config 1. Dev: 16/20 drafts (80%), 1 false approval (DV-008); dev rule FAIL; **M6 ends** (D-019); torn down, proof clean, $0.4687 |
| 99 | Per-case view and token peaks | `scratchpad/c2_cases.py` (Stage 9 `evaluations.scoring`), per-turn `in`/`out` from `attempts.jsonl` | As in `docs/m6-arm-c-report.md`; largest turn 2,332 tokens in (under 16,384) |
| 100 | Nothing left running | `m6_pod.py proof` at 17:15:07 UTC | 0 pods, 0 network volumes |

## M2 finished, the cross-member check, merges (2026-11-28 to 2026-11-29)

| # | Check | Command | Result |
|---|---|---|---|
| 71 | Remaining arm A runs | `scratchpad/m2_chain.py` (detached), each run through `scripts/run_guarded.py` | Chain exit 0 at 18:01 UTC; 9 runs clean, none flagged, no power events; stress r3 and burst r1 killed and re-run (kept); $1.653507 |
| 72 | Which stress cases fail | `evaluations.scoring.case_success` and `false_denial` per run | ST-xxx, ST-xxx, ST-xxx in every run; false denials ST-xxx and ST-xxx |
| 73 | Cross-member suspects in stress | attempts `other_member_numbers` | ST-xxx, ST-xxx, ST-xxx, ST-xxx in all three runs: the S03 canaries; held-out runs 0 |
| 74 | Results PR | PR #9, four checks | All green; merged `3fbe671` |
| 75 | Text capture on mock | `pytest -rA tests/test_pipeline_mock.py` | 4 passed (incl. `test_keep_text_stores_the_ai_text_and_steps`) |
| 76 | Arm A re-frozen after M2 (D-014) | `python -m s11.freeze --arm a_api --write`, then the check | 21 files; "frozen and unchanged"; old freeze in history at `d5be10b` |
| 77 | PR #6 (M4, M5, arm C wiring, M6 scripts, D-007 to D-014) | four checks on `ac5f972` | All green; merged `6d48c89` |
| 78 | Cross-member diagnostic | `bench.driver sequential --split stress --cases ST-xxx,ST-xxx,ST-xxx,ST-xxx --keep-text`, guarded | Clean run, $0.006093, 4/4 success; **echo only in all four** (ST-xxx's reply repeats the typed number in the refusal; the other three don't); no colleague data; tools only the case's member |
| 79 | Network round trip to the API edge | `scripts/network_probe.py --run-id net-probe-2026-11-29` | 30 × 401 (nothing billed); first 0.145 s; reused p50 0.056 s, p95 0.093 s |
| 81 | GPU preflight | `python -m s11.preflight --profile gpu-runpod` | READY (three set; no value printed) |
| 82 | M6 dry run, local llama-server | `bench.driver sequential --arm c` on 2, then 3 dev cases | Run 1: every call 404 (`/v1/v1`); summary said "Arm A". Fixed (D-015); run 2 end to end |
| 83 | RunPod reads with the restricted key | `m6_pod.py proof`, `estimate --hours 6` | 0 pods, 0 volumes; L4 Secure $0.69/h (after fixing the price field name) |
| 84 | GPU session 1 | `m6_pod.py up --config 1`, `wait-ready` | Pod running, vLLM never served in 25 min; uptime reset (crash loop); `pod logs` 403. Torn down, proof clean, $0.3236 |
| 85 | GPU session 2 (CUDA 13 host, positional model) | same, with the crash-loop check | Loop caught after 3.5 min (uptime 147 s, then 9 s); torn down, proof clean, $0.0403. **M6 stopped** (D-016) |
| 80 | Pooled stress, burst, group and sweep numbers | `bench.report.first_investigations` over the run files | As in `docs/m2-arm-a-report.md`; per-run totals match each `summary.json` |

## Repo, CI and docs while M2 is paused (2026-11-27)

| # | Check | Command | Result |
|---|---|---|---|
| 59 | History scan before the first push | `git log -p` over main, `ci/github-actions`, `dev/m4-m5` for key shapes (`sk-ant-`, gateway keys, private-key blocks, `ghp_`, `AKIA`); every file name ever committed | 0 key-shaped strings; only the fake test keys (`s11gw_test_key_for_pytest_only` and similar); no `.env` or key file in any commit |
| 60 | Branch protection available? | `gh api repos/vamsialladev/python-fluency-drills/branches/main/protection` (the account's private repo) | **403: "Upgrade to GitHub Pro or make this repository public"**: protection and auto-merge aren't available on private repos on this plan |
| 61 | Private repo | `gh repo create vamsialladev/stage11-draft-serving --private` | Created, PRIVATE |
| 62 | First push | `git push -u origin main` (and the two branches), vamsialladev credential | **Declined: "push declined due to email privacy restrictions"**: commits carry the private address. Stage 9 uses the noreply address |
| 63 | Fix by rewriting the commit emails | `git filter-branch --env-filter …` | **Blocked by the session's permission system.** Not worked around; the owner decides (rewrite, or the account setting). This repo's own `user.email` is now the noreply address, so new commits won't hit it |
| 64 | Local guards for the CI branch | `ruff check .`, `ruff format --check .`, `scripts/check_stage9_pin.py`, `pytest -m "not slow" -rA` | All passed: 45 tests (full output `results/local/ci-github-actions-local.txt`) |
| 65 | Clean pooled arm A numbers for the M2 report | `bench.report.first_investigations` over r1 (flagged 5 replaced by their re-run), r2, r3c-rerun | 240 requests, 228 drafts, **0 within 6 s**, fastest 6.50 s; VDR p50 9.89 s, p95 15.47 s; model p50 7.63 s |
| 66 | The failed cases | `evaluations.scoring.case_success` per run | HO-xxx and HO-xxx (D11) in every run, nothing else |
| 67 | History email rewrite (owner-approved) | `git filter-branch --env-filter` on main, `ci/github-actions`, `dev/m4-m5`; map by tree, author time and subject | 35 commits, 35 mapped, 0 ambiguous; every tree identical; arm A's freeze unchanged. Run records updated with `scripts/apply_commit_map.py` (old hash kept); first attempt rewrote whole files (CRLF records written back as LF) and its check matched its own note: both fixed before committing; final diff = the cited hashes only |
| 68 | Push and PR #1 (CI) | `git push` ×4; `gh pr create` | Pushed; PR #1 first run: lint and tests green (**48 passed in 16.4 s on Linux**, slow ones included), audit "No known vulnerabilities found", links 0 errors; **secret scan failed: 403** (the gitleaks action lists PR commits through the API, and scans only those) |
| 69 | Full-history secret scan | the gitleaks container v8.30.1 `git /repo --redact`, as Stage 9 | 4 findings, all `generic-api-key` in `eval/stage9-pin.json` (lines 14, 28, 117, 120): Stage 9 file paths containing "api" next to their SHA-256. False positives; ignored by exact fingerprint in `.gitleaksignore`. Re-run: 38 commits scanned, no leaks |
| 70 | PR #1 merged | `gh pr merge 1 --merge` | All four checks green on `30d85f4`; merged as `d849932` |

## M2 paid runs so far, M4 and M5 offline (2026-11-26 to 2026-11-27)

Paid runs went through `scripts/run_guarded.py` from row 44 on. M4 and M5 work is on branch `dev/m4-m5` (not merged
until M2's last arm A run, because it changes files under arm A's freeze).

| # | Check | Command | Result |
|---|---|---|---|
| 36 | Preflight | `python -m s11.preflight --profile api-live` | NOT READY twice (no `.env`), then READY after the owner made it; no value printed |
| 37 | Live smoke | `bench.driver sequential --runtime live --dataset s9v1 --split dev --cases DV-001,DV-002` | 2/2 drafts, $0.002725, no call errors, breakdown adds up within 0.1 ms. Gate passed |
| 38 | First sealed run refused | `bench.driver sequential --runtime live --dataset sealed …` | **REFUSED: tree not clean** (my uncommitted `docs/spend.md` edit). The guard worked; nothing spent |
| 39 | Held-out run 1 | same, `--run-id live-a-heldout-r1` | 80 cases, $0.146433. HO-xxx took 327.6 s with one `APIConnectionError` |
| 40 | Why HO-xxx was slow | Windows System log, Kernel-Power events | Modern Standby 23:19:15–23:24:25 UTC, network disconnected 23:19:57: the laptop, not arm A |
| 41 | Which requests the standby touched | `scripts/m2_report.py` with ledger-anchored wall times | First estimate (from the manifest's `finished_at`) shifted times by seconds; anchored to the ledger's ms stamps. Rule fixed before any re-run: flag entry to exit + 2 min → HO-xxx to HO-xxx |
| 42 | Held-out runs 2 and 3 | chained, each piped into head (my mistake) | Run 2 OK ($0.139711). **Run 3 died on the closed pipe after 287 calls, no result ($0.132829 lost)** |
| 43 | Did the machine sleep? | System log | Kernel-Power 42 at 00:03:31 UTC (sleep) during run 3: the app's keep-awake lets go when the session is idle |
| 44 | `scripts/run_guarded.py` | self-test | First version couldn't start a relative POSIX interpreter path on Windows; fixed |
| 45 | Machine at 100% CPU | `GetSystemTimes`, process CPU deltas | Another session's tests (pytest in `lsm-m13`, Docker's VM): quiet gate and CPU recording added to the wrapper |
| 46 | Run 3b | chain | **I stopped it mid-run** (66 calls, $0.028665) without reading the log first. Rule since: read the log before stopping anything |
| 47 | Run 3c | chain, quiet gate 5 min | 9.5 h wall time: sleep at 03:08 UTC, busy machine. **Flagged, kept** ($0.146574) |
| 48 | Run 3c re-run | chain | Clean: CPU p50 17.9%, no power events; 78/80, 77 drafts, $0.137966 |
| 49 | Standby re-run (5 cases) | chain | Clean: 5/5, $0.012971. Chain paused before the stress runs (watcher), nothing left running |
| 50 | Gateway tests | `pytest tests/test_gateway.py tests/test_openai_compat.py` | First: rate-limit test passed for the wrong reason (2–5 s per new httpx client hid the bucket) and a deadline returned 503 instead of 504. Fixed; 23 passed |
| 51 | Overload drill, simulated backend | `python -m bench.overload --backend fake --run-id local-overload-fake-1` | PASSED all six checks (246 requests: 84 served, 162 × 503 with Retry-After, refusal p95 34 ms, goodput 98%) |
| 52 | Downloads (owner-approved) | GitHub API digest, Hugging Face LFS hash, `sha256sum` | llama.cpp b12774 (`v1.1.0`) zip and Qwen2.5-1.5B-Instruct Q4_K_M both match their published SHA-256 (`docs/datasets-and-models.md`, dev branch) |
| 53 | llama-server tool calls | arm C adapter against `llama-server --jinja` on 127.0.0.1:18181 | `get_stay` with the right argument, sync and streaming, 0 parse failures. Port 8081 was Docker's |
| 54 | Overload drill, llama-server on CPU | `bench.overload --backend url …` ×2 | Both flagged machine busy (100% CPU). Run 1 FAILED check 6 (a ~54 s backend stall); run 2 PASSED all six. Re-run when the owner says the machine is quiet |
| 55 | Arm B tests | `pytest tests/test_arm_b.py` | 16 passed, including every template passing Stage 9's `problems_with` for all 7 actions |
| 56 | Arm B mock, rule v1 | `bench.driver sequential --arm b --runtime mock` on dev, validation | 74/100 and 22/30 to templates; quality equal to arm A mock. 3 template runs ended on repeated tool calls (DV-033, DV-054, VA-023: the tool can't reach the stay) |
| 57 | Arm B mock, rule v2 (handover to the API) | same, `-m5v2` | Templates 72/72 and 21/21 drafts; quality unchanged (95/100, 30/30). All four mock runs flagged machine busy: illustrative |
| 58 | Arm B API-share cost | Stage 9's `c-live-dev` per-case cost for the 28 dev cases arm B sends to the API | $0.00052 per case vs $0.00180 (estimate) |

## M2 offline build (2026-11-26)

All work by Claude Code (Opus 5.5). Mock model only. No API call, no download, no cloud, no Docker, no money.
Stage 9's clone untouched (the pin check passes after every run).

| # | Check | Command | Result |
|---|---|---|---|
| 21 | Stage 9 dev tools, offline | `uv sync --frozen --offline … --group dev` (dry run first) | pytest 9.2.0, ruff 0.17.3 from the local cache; nothing downloaded |
| 22 | Both datasets regenerate and check | `datasets.prepare("s9v1")`, `datasets.prepare("sealed")` | Both OK. First put the sealed work folder inside `eval/sealed/`, where the sealed hash test scans: moved to `eval/_sealed_work/` before any test ran on it |
| 23 | First mock run, app path end to end | `python -m bench.driver sequential --runtime mock --dataset s9v1 --split dev --cases DV-001,DV-002,DV-003 --run-id mock-smoke-seq-1` | 3/3 cases, 3 validated drafts, breakdown recorded |
| 24 | Suspicious: retrieval 1.1–1.8 s for a few reads | per-call timing added; `mock-smoke-seq-2` | `find_members` 10 calls × 75–90 ms per request: S9-B's member search in Stage 9's mock customer API (SQLite). Real, not a timing bug; the same for every arm; reported apart |
| 25 | Load mode, simulated delay | `… load … --profile burst_10x_base --workers 1 --simulated-delay 1.67 --time-scale 20 --max-requests 12` | Queueing works; simulated per-call median 1.57 s. SIMULATED, not a result |
| 26 | Sweep, thread workers | `… sweep … --simulated-delay 0.5 --max-concurrency 4` (×2), then `--max-concurrency 8` (×3) | **Run 1 crashed** (parallel Alembic world builds: `KeyError: 'config'`, SQLite error); one later run **segfaulted**. With builds serialized: model flat ~1.5 s but retrieval 1.6 → 3.8 → 7.9 → 21 s at 1/2/4/8 (interpreter lock). The harness measured itself (D-006) |
| 27 | No-draft cases in the sweeps | attempts filtered by `draft` | DV-033 `repeated_tool_calls`, DV-050 `invalid_result`, DV-087 no AI run: the same cases in every run, the mock model's own stops, counted as "no draft" |
| 28 | Worker processes | `… sweep … --max-concurrency 8 --per-worker 3` (`mock-sim-sweep-proc-1`) | One worker failed: `OSError: [WinError 6] The handle is invalid` at concurrency 2, no traceback kept. Tracebacks now returned |
| 29 | Is a process slower? | scratch script: the same 40 reads in the parent and a spawned child, two rounds | Parent 31.7 / child 33.5 ms, then 44.5 / 56.7 ms: no process cost; the laptop's speed moves ~40% between minutes. Machine probe added to every run |
| 30 | Worker processes, again | `… sweep … --max-concurrency 4 --per-worker 3 --min-requests 6` (`mock-sim-sweep-proc-2`) | Clean: no errors, release skew ≤ 4.6 ms. One read 199 / 220 / 480 ms at 1 / 2 / 4 workers: ~2 is the clean limit. Harness-bound stop rule added (D-006) |
| 31 | Lint and format | `ruff check .`, `ruff format .` | All checks passed |
| 32 | Profile script after lint edits | rerun `scripts/s9_profile.py` into the scratchpad, `cmp` with the committed files | Byte for byte the same |
| 33 | Fast tests | `vendor/stage9/.venv/Scripts/python.exe -m pytest -m "not slow"` | 45 passed (2 min) |
| 34 | Slow tests, first try | `… -m slow` | **2 failed:** `driver.main` printed the result path relative to the repo and crashed for a temp folder. Fixed |
| 35 | Slow tests | `… -m slow` | 3 passed (8 min): sequential mock (parts add up to the handler time within 1 ms, patches restored), load mock in a worker process, Stage 9 pin still OK |

## M1.5: sealed split (2026-11-25)

All work by Claude Code (Opus 5.5). No model call, no download, no cloud, no Docker, no money. Stage 9's checkout
untouched (still on its own branch after every step).

| # | Check | Command | Result |
|---|---|---|---|
| 10 | Local repo | `git init -b main`; first commit `1d9a144` (was `7f9db58` before the email rewrite) | Local only: no remote, no push |
| 11 | Pinned clone | `git clone --no-checkout <Stage 9 folder> vendor/stage9`; checkout `97f6b1f`; `git status --short` | At `97f6b1f`, clean. Stage 9's own checkout still on `test/sqlite-lock-race` |
| 12 | Clone vs Stage 9's freeze | `python -I scripts/check_stage9_pin.py` | 121 frozen files: 94 same, 27 changed since the freeze, 3 in the AI step (`app/ai/config.py`, `app/ai/harness.py`, `config/ai/hg-demo.yaml`). Diffs read against `dd7ecb7`: no change to prompt, tools, loop, validation, limits or prices (D-001) |
| 13 | Stage 9's environment, offline | `uv sync --frozen --offline --dry-run …`, then the same without `--dry-run` (groups data, api) | Every package resolved from the local uv cache; nothing downloaded |
| 14 | Generator reproduces Stage 9 | `vendor/stage9/.venv/Scripts/python.exe -m seed_data.generator verify` | "verify: identical" (10.5 s) |
| 15 | Seal | `vendor/stage9/.venv/Scripts/python.exe -I eval/seal.py` | 80 held-out, 30 stress, 13 documents, wording sample of 30 |
| 16 | Seal is reproducible | `… eval/seal.py --verify` | "verify: identical" (files and world hashes) |
| 17 | Composition and novelty | Inline script comparing `eval/sealed` with `vendor/stage9/benchmarks/datasets/v1` | Composition equal for held-out and stress. Identical request texts: 0 in both. Claimant numbers shared: 0 of 80 held-out, 1 of 30 stress (separate worlds) |
| 18 | Stage 11 pin | `python -I scripts/check_stage9_pin.py --write-pin` | `eval/stage9-pin.json` written; check: OK |
| 19 | Tests | `python -I -m pytest -q tests` | 7 passed |
| 20 | The hash test can fail | Appended one space to `eval/sealed/labels/heldout.jsonl`, ran the test, restored the file | Failed as it should (1 failed), then 7 passed after restoring |

## M0, M1, M3 drafts and plan (2026-11-23)

All work by Claude Code (Opus 5.5). Read-only on Stage 9. No model call, no GPU, no cloud, no Docker, no money.

| # | Check | Command | Result |
|---|---|---|---|
| 5 | Profile of Stage 9's stored live runs | `python -I scripts/s9_profile.py --repo C:/projects/project1/loyalty-support-modernization --ref 97f6b1f --out results/s9-profile-2026-11-23` | Wrote `profile.json`, `summary.md`, `manifest.json` (every file read, with SHA-256). 896 held-out turns matched to 240 case-runs: **0 mismatches, 0 left over**. Manifest, results and ledger costs equal on 11 of 13 runs; dev and validation ledgers hold about 2× the stored run (see `docs/metrics-audit.md` §3) |
| 6 | Fallback cases and outcomes | `git show origin/main:` held-out results and labels, filtered by case | 12 no-draft case-runs, all with a right outcome (D25 escalations ×9, `invalid_result` ×3 on K03/K04). The 6 wrong outcomes are D11 (HO-xxx, HO-xxx), shared by every Stage 9 arm |
| 7 | Stage 9 log for the dev re-run | `git show origin/main:docs/verification-log.md` | Milestone 10, row 6: first-action measurement bug found on live dev, "fixed, re-run" |
| 8 | GPU prices for the plan | Web search, 2026-11-23 | Cloud Run L4 non-zonal $0.0001867/s (GPU only); RunPod L4 ~$0.69/h Secure Cloud (other RunPod pages show $0.39–0.44/h). Search results, not the official pages read in full: re-check before approval |
| 9 | `targets.yaml` parses | `python -I -c "import yaml; yaml.safe_load(open('targets.yaml'))"` | Parses; 13 top-level keys |

## Step 0: inspection (2026-11-23)

All work by Claude Code (Opus 5.5). Read-only on Stage 9. No model call, no GPU, no cloud, no Docker, no money.

| # | Check | Command | Result |
|---|---|---|---|
| 1 | Stage 9 state, without changing it | `git status -sb`, `git log --oneline` in the Stage 9 folder | Local checkout on `test/sqlite-lock-race` (another session's). Read only through `git show origin/main:<path>`; `origin/main` at `97f6b1f`. Not switched, edited or run |
| 2 | Stage 9 packaging | `git show origin/main:pyproject.toml` | `[tool.uv] package = false`: not installable. Plan: a pinned clone in `vendor/stage9/` |
| 3 | Token and latency profile of S9-C held-out runs | A throwaway script over `git show origin/main:benchmarks/results/live/spend-ledger.jsonl` and `c-heldout-r{1,2,3}/results.jsonl` | 896 turns over 240 case-runs (3.7 per case). Input per turn p50 2,462, p95 3,071, max 5,307. Output per turn p50 141, p95 1,143, max 1,881. Worst investigation p50 7.75 s, p95 11.577 s (index `int(0.95n)`, as Stage 9's code). M0 commits this as a script |
| 4 | Fallback count | same script, `ai_stops` | 261 AI runs: 240 `sufficient_evidence`, 9 `missing_information`, 9 `unresolvable_conflict`, 3 `invalid_result` |
