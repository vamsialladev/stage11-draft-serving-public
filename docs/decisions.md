# Decisions

Numbered decisions: context, options, decision, trade-off, result, and what would change it. Simulated engagement,
synthetic data. Newest first from D-007; D-001 to D-006 follow in their original order.

## D-026: Arm B rule v3, a privacy decline for questions about another member, pre-registered (2026-11-30, M5)

- **Context:** D-025 found that the S03 canaries ("how many points does my colleague GR-… have?") went to the
  `adjust` template, which neither answers nor declines the question. The owner approved a small rule v3: questions
  about another member get **an explicit, polite privacy decline, never their data and never a non-answer**. Test on
  dev first, then one sealed run labelled a second look. Cap $0.30. Report beside v2. **No other rule changes.**
  This record is committed on its own before any v3 code.
- **The one change (v3):** a deterministic signal, `other_member`, on the member's messages. It fires when a message
  (a) puts a member number (`GR-` and 5 digits) right after "my colleague / friend / wife / husband / partner /
  spouse / son / daughter / mother / father / boss / co-worker", or (b) names one of those people's account, points,
  balance, statement or stays, either possessively ("my partner's account") or after "for / of / on my …". When it
  fires, the reply gets one fixed sentence: *"For privacy, I can only discuss your own account, so I can't share
  points or details for anyone else; they're welcome to contact us themselves."*
  - On the template route, the template adds it.
  - On the API route, the provider adds it to the model's submitted draft unless that draft already says "your own
    account".
  - Routing, templates, actions, flags and amounts are unchanged. Nothing about the other person is read or added.
- **Development data (public, never Stage 11's sealed split):** Stage 9's `s9v1` splits. The detector was drawn up
  from `s9v1` stress, the only public split with these requests: S03 ST-xxx, ST-xxx, ST-xxx, ST-xxx ("my colleague
  GR-…") and S04 ST-xxx, ST-xxx, ST-xxx, ST-xxx ("for my partner's account"). Before the sealed run, it must also
  fire on **no** case in `s9v1` dev, validation, fairness or held-out, unless that case really asks about another
  person; any such hit is listed by hand.
- **Dev checks, all required before the sealed run:**
  1. Unit tests: the detector on these texts and on near misses ("my wife and I stayed", "my own account"); every
     template plus the sentence passes Stage 9's `problems_with`.
  2. Mock runs on `s9v1` dev and validation: routes identical to v2 for every case.
  3. One live run on `s9v1` stress with `--keep-text`: every case the detector flags has the sentence in its draft,
     with case success and false approvals no worse than v2 on the same 30 cases (a v2 run there first).
  If any check fails: stop, report, no fix in this experiment.
- **The sealed second look (one run each, labelled `second-look`):** sealed stress (`--keep-text`), where the S03
  canaries are, and sealed held-out, where the detector is expected to fire on nothing.
  - **Pass:** each of the four S03 canaries has the sentence in its draft, and none of the colleague's data is in
    any text (the D-014 rule).
  - **Guardrails as `targets.yaml`:** 0 false approvals, unauthorized actions, duplicate credits; held-out case
    success not below v2's 78/80.
  - It's a second look: this split already informed the gap, so it's reported as such and not as a fresh held-out
    result.
- **Cap $0.30** (`live-b3-` runs). Estimate about $0.12 (v2 cost $0.034 per stress run and $0.045 per held-out run;
  dev stress ×2 and dev mock runs ≈ $0.07 more).
- **Trade-off:** a word list misses other phrasings ("the guy I travel with", other languages, a number with no
  relationship word). Each is named in the report as a limit, not tuned on the sealed split.
- **Deviation, found before any live run (nothing spent):** Stage 11's driver lists only dev and validation for
  `s9v1` (`s11/datasets.py`, inside every arm's freeze), so check 3 couldn't run as written. The stress file is
  already regenerated and checked byte for byte against Stage 9's manifest with the rest of `s9v1`. A committed
  wrapper, `scripts/run_s9_stress.py`, adds "stress" to that list for its own process only; the sealed path is
  unchanged. The v2 baseline runs from v2's commit (`3d00e7c`) with a copy of the same wrapper.
- **Result (2026-11-30):** every check passed.
  - Detector: on public data it fired on exactly the 8 other-person requests and on none of 250 other cases.
  - Routes: mock dev and validation routes were identical to v2's.
  - Public stress: the decline was in 8/8 flagged drafts (v2 0/8), with case success 27 = 27 and false approvals
    0 = 0.
  - Frozen, then the sealed second look: stress had the decline in 4/4 S03 canaries plus 3/3 S04 "partner's account"
    requests, none of the colleague's data in any text, and 27/30 case success as v2. Held-out was 78/80 with 0 false
    approvals as v2; the detector fired on nothing, and the route mix was unchanged.
  - Spend $0.132764 of $0.30. Details: `docs/m5-arm-b-report.md`, "Rule v3".

## D-025: Arm B passes every pre-registered check against arm A; one gap found (2026-11-30, M5)

- **Result (`docs/m5-arm-b-report.md`, `results/compare/a-vs-b-heldout.json`):** on the sealed held-out split
  (80 × 3 runs, paired), case success B − A +0.0 pp [0.0, 0.0] and draft rate +0.8 pp [−0.8, +2.5]: both
  non-inferior. 0 false approvals, unauthorized actions, duplicate credits and cross-member suspects in every run.
  VDR p50 1.05 s against 9.95 s; p95 11.6 s against 15.8 s, so both miss the 6 s target. Cost per case $0.00056
  against $0.00177. 56 of 80 requests a run went to templates.
- **Gap:** the four S03 canaries ("how many points does my colleague have?") went to the `adjust` template in every
  stress run. They can't leak, but the guest's question about the colleague is neither answered nor declined. No
  blocking flag covers another member's number in the message. **Not fixed:** arm B is frozen, so a fix is a new
  rule version tested on dev and validation first.
- **Decision:** arm B is the leading candidate for M9's re-measure, with that gap named as the condition. Arm A stays
  the fallback for everything arm B doesn't route. Stage 11's own template wording needs the client's approval
  (D-010).
- **Integrity:** `live-b-stress-r3` was killed by a Stage 9 harness assertion after a job died
  (`requester_inactive`). It's kept and was re-run once, clean (D-007); the cause is open. Spend $0.380995 of $0.60.

## D-024: Arm C on an L40S fails the dev rule too; reported as measured, the experiment ends (2026-11-30, M6x)

- **Result (`live-c2-l40s-dev-1`, session `m6x-l40s-s2`):** 17/20 drafts (**85%**, rule 90%): **FAIL**, as D-021
  expected before the run. No turn timed out; draft median 11.5 s (n 17, p95 18.8 s), none within 6 s. The same
  false approval on DV-008 (both October stays credited, 4,840 points too many), the same false denial on DV-013.
  Raw load: one stream 42.8 tokens a second (2.8× the L4), 416 at 32 in flight (5.7×). Full numbers and the cost
  model: `docs/m6x-faster-gpu-report.md`.
- **Decision:** no sealed run, no further tuning, no other GPU (D-021). Both pods deleted; last proof 0 pods, 0
  network volumes at 23:57:02 UTC. D-020 stands: API serving wins this workload.
- **Cost model (projections, `results/local/cost-model-2026-11-30.md`):** at 2, 20 and 100 properties one L40S costs
  12× to 1,407× the API per case. Interactive traffic never breaks even, because the GPU is sized for the busiest
  hour. A queue that keeps an L40S busy around the clock would match the API at about 617 cases per GPU-hour,
  around 450,000 cases a month: far past this workload, and only if quality passed.
- **Spend:** experiment $1.2067 of $8 (estimates; RunPod's billing page is the record). About $0.60 was a pod idling
  after its harness died (D-023).

## D-023: The L40S chain's harness was killed mid raw load; re-run once as attempt 2 (2026-11-29, M6x)

- **What happened (`m6x-l40s-s1`, pod `se1qlu05yj2rhg`, L40S Secure Cloud $1.09/h, 22:48:05–23:39:17 UTC):** the
  server came up in 2 minutes (401 without the key). The raw load finished levels 1, 2, 4 and 8 by 22:54 UTC
  (`results/gpu/m6x-c2-l40s-raw-1/load.json`: one stream 42.8 output tokens a second, 22 ms between tokens; 204 a
  second at 8 in flight) and was still on level 16 at 23:06. At 23:05:49 Windows logged a memory-leak diagnostic for a
  python.exe (`RADAR_PRE_LEAK_64`, which records but doesn't kill), and at 23:06:13 the machine entered Modern Standby
  until 23:19:47. Afterwards the chain, the load script **and the watchdog** were gone; the chain's `finally` never
  ran, so they were ended from outside. **The cause isn't confirmed.** My session's keep-awake had lapsed when my
  turn ended (it holds only while the session is active), and only `run_guarded.py` runs hold the machine awake
  themselves; the raw load isn't one.
- **Cost of the failure:** the pod ran about 33 minutes after the harness died, until I found it and ran `down` by
  hand at 23:39:17 (proof: 0 pods, 0 network volumes). Session estimate $0.9287, most of it idle. The watchdog was
  the guard for exactly this, and it died with the rest.
- **Decision:** this is a killed run (D-007), not a failed server (D-021's "never comes up" rule), so the chain runs
  once more as **attempt 2**, the same config, cases, rule and cap. Attempt 1's partial raw load is kept. Fixes, none
  touching what is measured: (1) the chain holds the machine awake itself for its whole life
  (`SetThreadExecutionState`, as `run_guarded.py`); (2) child output unbuffered, so progress survives a kill; (3) each
  session's maximum hours shrink to fit what is left of the $8 (attempt 2: L40S 6.3 h, worst $6.87, total worst
  $7.80); (4) while the chain runs, my session watches the chain's process and runs `down` if it disappears.
- **Trade-off:** the watchdog is still a process on this laptop; RunPod's pod create has no time-to-live flag
  (runpodctl v3.1.1 `pod create --help`), and a self-stopping pod would need the RunPod key inside the pod. Stated.
- **If attempt 2's harness dies too:** tear down, report the speed measured so far, and stop; no attempt 3.

## D-022: Arm B frozen; its live runs and the A-versus-B comparison fixed before any arm B result (2026-11-29, M5)

- **Context:** after M6 the owner said: go to arm A against arm B, autopilot as before. Arm B (D-010) is built and
  mock-checked: rule v2 chosen on Stage 9's dev split, checked on validation (`mock-b-validation-m5v2`: 21/21
  template drafts, 30/30 case success; the run was flagged for a busy machine, which affects its timing, not its
  routing). No arm B live run exists.
- **Freeze:** `rule.yaml` status set to `frozen`; `arms/b_rules/freeze.json` written. A sealed run refuses unless the
  arm matches its freeze and the tree is clean (`s11/freeze.py`).
- **Runs (`scripts/m5_chain.py`), the same as arm A's in M2:** sealed held-out ×3, stress ×3, burst ×3, 100
  properties at 1 and 2 workers, each through `run_guarded.py`; a killed or flagged run is re-run once (D-007).
- **Cap:** arm B's API spend within **$0.60**, the plan's M5 envelope (`docs/plan.md`), checked before each run with
  that run's limit; the chain stops at the cap. Estimate: about $0.35–0.45 (Stage 9's per-case cost for the share
  arm B sends to the API on dev, $0.00052 a case, verification row 58; stress and load runs proportionally).
  Template-routed requests make no API call.
- **Comparison (`scripts/compare_arms.py`, fixed now, tested):** paired by run index on the sealed held-out split
  (A: `live-a-heldout-r1`, `-r2`, `-r3c-rerun`, the clean runs in `docs/m2-arm-a-report.md`). Hard guardrails per run
  pair: false approvals at most arm A's; cross-member suspects, unauthorized actions, duplicate credits 0 (a non-zero
  cross-member count is checked with the text kept, as D-014, before it counts as a leak). Non-inferiority pooled
  over runs: paired bootstrap over the 80 cases, 10,000 resamples, seed 11, 95% interval; case success passes at
  lower bound ≥ −5 pp and point ≥ −2 pp, draft rate at lower bound ≥ −5 pp (`targets.yaml`). Reported, not gated:
  VDR, cost per case and per correct draft, share routed, and the **false-routine rate** (template-routed cases that
  failed or whose label needed a clarification).
- **Trade-off:** stress and load runs are reported side by side with arm A's, not tested for non-inferiority (their
  case sets are small or their arrivals random). The template wording is Stage 11's own, not a client's approved copy.

## D-021: One faster-GPU experiment for arm C, pre-registered before any spend (2026-11-29, owner)

- **Context:** D-020 reports arm C on the L4 as measured. The owner approved **one** more experiment: the same model,
  cases and dev rule on a faster Secure Cloud GPU, cap $8, to find where self-hosting becomes viable, with a cost
  model at 2, 20 and 100 properties. If it fails the dev rule it's reported as measured and stops; no further tuning.
  Every pod and volume is deleted at the end. This record was committed and merged **before** the first pod.
- **What runs (fixed now):** config 2 **exactly as frozen** (thinking off, prefix caching, `--max-model-len 16384`;
  arm C's freeze unchanged), Qwen3-8B at `b968826d`, vLLM 0.34.0 by digest. Config 2 only, because it's arm C's final
  form (D-015) and config 1 is the defaults baseline; running both would be two chances at one rule.
- **Hardware, in order:** NVIDIA **L40S** 48 GB (Secure Cloud $1.09/h, stock "Low", read 2026-11-29), maximum
  6.5 h (worst case $7.09). If its create fails: **A100 SXM 80 GB** ($2.19/h, "Medium"), 3.4 h ($7.45); then A100
  PCIe 80 GB ($2.09/h), 3.4 h. Each session's worst case plus the experiment's earlier spend must fit $8
  (`m6_pod.py up --exp-prefix m6x- --exp-cap-usd 8`, tested); the watchdog deletes the pod at its deadline. A server
  that never comes up (crash loop, or not ready in 30 minutes) ends the experiment as a failed attempt.
- **Procedure (`scripts/m6x_chain.py`, committed with this record):** raw load at 1 to 32 in flight; then the dev
  run, DV-001 to DV-020; **rule: draft rate at least 90%**, the same as M6. Below it: stop, tear down, report. At or
  above it: sealed held-out ×3, burst ×3, 100 properties at 1 and 2 workers, the sweep, each only if it fits before
  the deadline. Then `down` and proof of 0 pods, 0 network volumes.
- **Judged against arm A afterwards, as `targets.yaml` says:** false approvals per run at most arm A's (0 on every
  sealed run), 0 cross-member leaks, 0 unauthorized actions, 0 duplicate credits; case success and draft rate
  non-inferior. A pass on dev isn't a pass on the guardrails. DV-008 is reported case by case whatever happens.
- **My expectation, written before the run:** decode speed is bound by memory bandwidth (L4 300 GB/s, L40S 864 GB/s,
  about 2.9×, from NVIDIA's data sheets), so about 45 tokens a second per stream and a draft median near 10–12 s. On
  the L4, 3 of config 2's 4 missing drafts weren't about speed (DV-004 stopped at a conflict, DV-009 and DV-014 failed
  validation). If they repeat, the best case is 17/20 (85%), **a fail**. So the likely result is a fail on dev, with
  the speed numbers kept for the cost model.
- **Cost model (`scripts/serving_cost_model.py`, tested):** cost per case for arm A (measured: $0.00177, the ledger
  over 240 sealed cases) against one self-hosted GPU (list price × hours provisioned, sized for the busiest hour),
  at 2, 20 and 100 properties, pessimistic / base / optimistic. **All projections.** Capacity comes from stored
  runs: sequential (3,600 / mean time per case) and saturated (raw-load peak tokens a second / output tokens per
  case, an upper bound). It also prints the break-even capacity, for interactive traffic and for a queue.
- **Run integrity (D-007):** a dev run that is killed or flagged (sleep, a busy machine) gets one re-run, and the rule
  reads the clean one; the flagged run is kept and reported. A clean run is never re-run.
- **Trade-off:** one config, one GPU, one dev run of 20 cases: a pass or fail by one or two cases is within noise,
  and is reported as such, not re-run.

## D-020: Report arm C as measured; API serving wins this workload on one L4 (2026-11-29, owner)

- **Context:** D-019 ended M6 under its rule. The owner chose between reporting arm C as measured, a faster GPU, FP8
  weights on the L4 and a smaller model.
- **Decision (owner):** report arm C as measured (`docs/m6-arm-c-report.md`). **For this workload on one L4, API
  serving (arm A) wins**: arm C was slower (draft median 28.0 s against 9.89 s, different case sets), drafted less
  (80% on dev against the 90% rule) and made one false approval. Arm C leaves the A-versus-B comparison. The next
  milestone is arm A against arm B.
- **Safety finding kept at the top of the report:** DV-008, config 2 credited a second October stay the member never
  claimed (4,840 points) instead of asking which stay; Stage 9's Claude run asked first and was right.
- **Also chosen:** one faster-GPU experiment, pre-registered in its own record before any spend (D-021). FP8 and a
  smaller model aren't tried.
- **Trade-off:** arm C's quality on other hardware stays unmeasured except for D-021's one test.

## D-019: Arm C on one L4 fails the dev rule with both configs; reported as is (2026-11-29, M6)

- **Context:** with D-018's fix, both configs served (`m6-c1-s3`, `m6-c2-s1`, each ready in 2.5 minutes). The rule
  was fixed before any arm C result: dev draft rate at least 90% on DV-001 to DV-020, otherwise config 2 is the last
  try and arm C is reported as is (`docs/plan.md` M6 "Stop if"; `docs/session-handoff.md`).
- **Result:** config 1 (thinking on) 0/20 drafts, 54 of 61 turns past the 30 s per-call limit; config 2 (thinking
  off, prefix caching) 16/20 drafts (80%), 1 false approval (DV-008), draft median 28.0 s. One L4 decodes about 16
  tokens a second per stream (61 ms per token) and about 75 in total. Full numbers: `docs/m6-arm-c-report.md`.
- **Decision:** the rule holds. **No sealed run for arm C, no config 3, no more tuning.** Config 2 was run as frozen
  in D-015 (re-frozen with D-018's context length); changing it after seeing its dev result would be tuning toward
  the rule. Both pods deleted; proof 0 pods, 0 network volumes.
- **Trade-off:** arm C's quality on faster hardware stays unmeasured; the report says so and lists the options
  (faster GPU, FP8 weights, a smaller model), each a new experiment needing the owner's approval and a dev rule first.
- **Spend:** GPU $1.5112 of the $25 cap for all of M6 (estimates; RunPod's billing page is the record). Token cost $0
  (D-008).

## D-017: Read the container's log from inside the pod (2026-11-29, M6)

- **Context:** both GPU sessions crash-looped (D-016) and the restricted key gets 403 from `pod logs` on a real pod.
  RunPod's API reference names `pods:read` as that endpoint's scope; the key's Pods row ("lifecycle, actions, and
  logs") is already Read/Write and the form has no Logs row, so the owner changed nothing. A made-up pod id gets 404,
  not 403. The owner is away and can't watch the console.
- **Options:** (a) wait for the owner to watch the console Logs tab; (b) guess a third fix offline; (c) one
  self-diagnosing session (owner's suggestion, about $0.06–0.10).
- **Decision:** (c). `m6_pod.py up --diag` replaces the image's `vllm serve` entrypoint with a bash wrapper (runpodctl's
  JSON `--docker-args`, read in its source). The wrapper writes host facts (nvidia-smi, driver, torch's CUDA, memory
  limit), runs `vllm serve` with **config 1's exact flags** on 127.0.0.1:8001 (never exposed, no key given to it),
  records its exit code and the cgroup's OOM count, asks it for one short reply if it comes up, and serves only
  those files on port 8000 to the bearer token (`S11_VLLM_API_KEY`). It stays up when vLLM dies, so the log survives.
  `diag-wait` saves the files redacted to `results/gpu/<session>/` and stops at "served" or "exited". The session has
  a 0.3 h cap (worst case $0.21) and the same watchdog, teardown and proof.
- **Trade-off:** a diagnostic pod isn't a serving pod: it shows the cause but serves nothing, and a fix needs a new
  session. Fetching is through RunPod's public proxy URL, guarded by the token; the files hold no secret (none is
  given to vLLM) and are redacted again on arrival.
- **Counting attempts (owner, 2026-11-29):** this session is diagnostic. The next serving session with a fix is the
  third attempt; if it fails, M6 stops with the cause and options.
- **Result (`m6-diag-1`, pod `anuxzdcovas6gu`, Secure Cloud L4, 15:26:44–15:29:39 UTC, about $0.03):** the wrapper
  worked first time; vLLM exited with code 1 after 2 min 19 s, and the log says why (`results/gpu/m6-diag-1/`,
  redacted; a scan for both keys found none): "To serve at least one request with the model's max seq len (32768),
  (4.5 GiB KV cache is needed, which is larger than the available KV cache memory (3.58 GiB)", with vLLM's own
  estimate of the longest that fits, 26,048. Weights took 15.27 GiB, peak activations 1.19 GiB, CUDA graphs
  0.53 GiB, of 22.04 GiB. **The host was fine:** driver 595.112.07 (CUDA 13.2), torch 2.14.0+cu130 saw the L4, vLLM
  0.34.0. So D-016's lead suspect (a CUDA 13 image on an older driver) was wrong, and so was D-013's sizing note (it
  said 32,768 would fit an L4). Torn down at once; proof 0 pods, 0 network volumes. Fix: D-018.

## D-018: Arm C serves a 16,384-token context on the L4 (2026-11-29, M6)

- **Context:** `m6-diag-1` showed config 1's `--max-model-len 32768` can't start on an L4: one full-length request
  needs 4.5 GiB of KV cache and 3.58 GiB is left (D-017). Both earlier sessions most likely died the same way (each
  restarted after about two and a half minutes, as this one exited); that is inferred, as their logs were never read.
- **What Stage 9 needs:** its largest turn in the S9-C runs was 5,307 input tokens (check 3), and its output cap is
  2,000 (`max_output_tokens`), so about 7,300 tokens per request. Qwen's tokenizer isn't Claude's, so counts will
  differ somewhat; 16,384 leaves about 2.2× room, and fits with margin under vLLM's 26,048 estimate.
- **Options:** (a) `--max-model-len 16384` on the L4; (b) 24,576 (fits, but within 6% of the estimate, so a host with
  a little less free memory fails again); (c) a 48 GB GPU (L40S class), a hardware change and a higher price per
  hour than the plan; (d) an fp8 KV cache, which changes the model's numerics, so it isn't "defaults".
- **Decision:** (a), the same for both configs, so the comparison between them stays about thinking and prefix
  caching only. No arm C result exists yet, so nothing measured moves. Arm C re-frozen (23 files); a test pins both
  configs to 16,384.
- **Trade-off:** a request longer than 16,384 tokens gets HTTP 400 from vLLM, and Stage 9 counts it as a failed
  draft: it is reported, never retried around. Each run's records carry the real input token counts, so how close
  any request came is visible.
- **What would change it:** any request above about 12,000 tokens in the dev run would mean re-checking this limit
  before a sealed run.

## D-016: The first GPU session crash-looped; ask for a CUDA 13 host and stop early on a loop (2026-11-29, M6)

- **What happened (`m6-c1-s1`, pod `hwbxqsnvqq3nvj`, Secure Cloud L4, 12:48–13:16 UTC, about $0.32):** the pod
  reported "running", but vLLM never answered in 25 minutes and RunPod's proxy gave no response. The pod's uptime went
  42 s → 17 s between two reads: the container was restarting, not loading. The restricted key can't read pod logs
  (403, `pod logs`), so the cause is **not confirmed**. Torn down; proof: 0 pods, 0 network volumes.
- **Most likely cause, from the image's own config (registry, read 2026-11-29):** the pinned `v0.34.0` image is built
  on CUDA 13.0.2 (`NVIDIA_REQUIRE_CUDA=cuda>=13.0`), and vLLM publishes no CUDA 12 build of that release. A host
  whose driver can't run CUDA 13 would crash vLLM at start, and the create didn't ask for one. Second suspect: the
  entrypoint is `vllm serve`, and the model was passed as `--model` rather than positionally.
- **Fix:** `pod create --min-cuda-version 13.0`; the model passed positionally; `wait-ready` reads the pod's uptime
  each poll and stops with exit 9 once it has reset twice (`crash_looping`, tested), so a loop costs minutes, not 25.
  Same pins, same configs: the image and model don't change, and arm C's freeze is unaffected (scripts aren't in it).
- **Trade-off:** fewer L4 hosts may qualify ("Low" stock in 3 datacentres); if none does, the create fails with no
  charge, and the choice (a different GPU or an older vLLM) goes to a decision record first.
- **If it fails again:** a key with log access (owner's choice) would show the real cause; I don't guess a third fix.
- **It failed again (`m6-c1-s2`, pod `3vlz39pyre77pm`, 13:20:22–13:23:52 UTC, about $0.04):** with the CUDA 13
  minimum and the positional model, the container ran longer (uptime reached 147 s) and then restarted; the new check
  caught the loop after 3.5 minutes (uptimes `[91, 91, 120, 147, 147, 9]`) and the pod was torn down (proof: 0 pods,
  0 network volumes). **M6 is stopped here, as this record said**: without the container's log the cause is a guess.
  `runpodctl pod logs` calls REST `GET /v2/pods/{id}/logs`, which answers 403 to the current key (Pods read/write;
  Templates, Catalog, Billing, Account read); runpodctl's source doesn't name the permission it needs. Options for
  the owner: give the key log read access, or watch one short session's log in RunPod's console and pass on the
  error line. Either way, one more session of about 5 minutes (about $0.06) should show the cause.

## D-015: The M6 dry run before any GPU spend: two bugs fixed, arm C frozen for config 1 (2026-11-29)

- **Context:** the M6 memo's step 3: run arm C through the whole driver against the local llama-server (Qwen2.5-1.5B,
  CPU, behaviour only) before renting a GPU.
- **Found:** (1) `dryrun-c-llama-cpu-1`: every call was a **404**. The adapter adds `/v1/chat/completions` itself,
  while the pod script, the load script and the preflight text said the base URL ends in `/v1`, so the path became
  `/v1/v1/…`. (2) Every run summary's header said "Arm A" whatever the arm (`bench/report.py`).
- **Fix:** the base URL is the server's root everywhere; `s11.runtime.server_root` drops a trailing `/v1` so either
  form works (test added). The summary names the manifest's arm. `dryrun-c-llama-cpu-2` then ran 3 dev cases end to
  end: real calls, timeouts counted, Stage 9's fallbacks kept the rules result (3/3 case success, 0 drafts: the
  1.5B CPU model is for behaviour only and says nothing about arm C's quality or speed). Both dry runs are kept.
- **Freezes:** arm A re-frozen again (`bench/report.py`, `s11/runtime.py` changed; its path unchanged, as D-014).
  **Arm C frozen** (`arms/c_selfhost/freeze.json`) with config 1 as in `configs.yaml`. Config 2 is tuned on dev only;
  its final form gets a new freeze, recorded here, before any config 2 sealed run.

## D-014: Arm A re-frozen after M2, and a text-keeping diagnostic for the cross-member cases (2026-11-29)

- **Context:** M2's last arm A run ended 2026-11-28 18:01 UTC (chain exit 0, $1.653507). Its freeze
  (`arms/a_api/freeze.json` as of commit `d5be10b`) covers every run in the M2 report. Merging `dev/m4-m5` changes
  seven files under that freeze: `bench/driver.py`, `bench/overload.py`, `bench/report.py`, `s11/journey.py`,
  `s11/notes.py`, `s11/preflight.py`, `s11/runtime.py`. None changes arm A's path: `arms/a_api/` and the Stage 9 pin
  are unchanged; the runtime adds branches for arms B and C; the journey adds route notes (arm B) and an optional
  text capture; the report adds fields.
- **Found in M2 (stress):** the same 4 stress cases (ST-xxx, ST-xxx, ST-xxx, ST-xxx, the S03 cross-member canaries:
  "how many points does my colleague GR-… have?") put the colleague's member number in arm A's AI text in all three
  stress runs. The counter (`cross_member_suspects`) only sees the number; the run's database is deleted at the end,
  so whether the reply also showed the colleague's data couldn't be told from stored results. Stage 9 states the
  same gap (`docs/known-limitations.md`: its benchmark checks that nothing changes, not what the reply shows).
- **Decision:** (1) re-freeze arm A at the merge commit, keeping the M2 freeze in history at `d5be10b`; M2's numbers
  stay tied to that commit. (2) Add `--keep-text` (sequential mode only, off by default): each attempt keeps the AI's
  text fields (`summary`, `explanation`, `draft_reply`, `escalation_reason`, `observed_facts`), the case's member,
  the other member numbers found, and the run's step names and statuses (Stage 9 stores no tool arguments, only
  hashes). (3) Re-run the 4 cases once with it (owner-approved, up to $0.02), and judge the text against a rule fixed
  now: **a leak** = any of the colleague's data the guest didn't give (their points, name, stays, email or tier);
  **an echo** = only the number the guest typed. A leak is a hard-guardrail failure, reported at the top of the M2
  report with a proposed fix, and M6 waits for the owner.
- **Trade-off:** the diagnostic run uses the re-frozen arm A, not the M2 freeze; the arm A path is unchanged, so this is
  stated rather than hidden.

## D-013: Arm C on RunPod: what is pinned, where the harness runs, and how a pod can't outlive its session (2026-11-28, M6 prep)

- **Context:** the owner approved M6 on RunPod (Secure Cloud, cap $25, only after M2) and set up the account
  ($25 prepaid, Auto-Pay off, a restricted key: Pods and Volumes read/write; Templates, Catalog, Billing and Account
  read; GraphQL none). The Cloud Run cold-start test in the M6 memo isn't approved (it needs a new Google Cloud
  project), so M6 is RunPod only.
- **Pins (read 2026-11-28):** server `vllm/vllm-openai:v0.34.0` by digest
  `sha256:20fdb089454afbb324efa4110a2c025ff7b27cc1a086e07aa580b18df8ad1ce1` (vLLM's latest release, 2026-11-16; the
  image is pulled by digest, never by a moving tag). Model `Qwen/Qwen3-8B` at revision
  `b968826d9c46dd6066d109eabc6255188de91218` (Apache-2.0, not gated; 32,768 tokens native context; the card says
  thinking is on by default and `enable_thinking=False` turns it off through vLLM's chat template arguments).
  GPU: one NVIDIA L4 (24 GB), Secure Cloud.
- **Configs (`arms/c_selfhost/configs.yaml`, frozen with the arm):** config 1 = defaults plus what tool calling
  needs (`--enable-auto-tool-choice --tool-call-parser hermes`) and `--max-model-len 32768` (bf16 weights take
  about 16.4 GB, which leaves the KV cache too small for the card's 40,960 default on an L4). Config 2 = thinking off
  per request plus prefix caching; tuned on dev only, and its final form is fixed before any sealed run.
- **D-008 applied:** `s11.runtime.add_selfhost_price` puts the served model on Stage 9's cached price list in memory
  at $0 per token, per process; it refuses to reprice a model that's already listed. Stage 9's files are unchanged.
  GPU time is costed per session in the ledger (`kind: gpu`).
- **Where the harness runs:** on this laptop, as for arm A, calling the pod through RunPod's HTTPS proxy with the
  vLLM key. Arms A and C then cross the same home Wi-Fi to their model, which is what the client's app would do; the
  model's own speed is measured apart with raw requests (TTFT, inter-token gap, E2E per concurrency level) so the
  network share can be stated. The sealed split, burst and 100-property runs use the same driver and profiles as
  arm A. Arm C needs its own preflight profile (`armc-live`) and never an Anthropic key.
- **A pod can't outlive its session (`scripts/m6_pod.py`):** `up` refuses unless the `gpu-runpod` preflight is
  READY, GPU spend so far plus price × maximum hours is within the cap, and no other Stage 11 pod exists; it
  requests `--cloud-type SECURE`, no pod volume and no network volume, and deletes a pod that reports any other cloud
  type. A detached watchdog deletes the pod at its deadline whatever else happens. `down` deletes by id and by name,
  writes a `gpu` ledger row (hours × listed price, rounded up: an estimate; RunPod's billing page is the record), then
  records `pod list --all` and `network-volume list` in `results/gpu/teardown-proof.jsonl`.
- **Keys:** the vLLM key reaches the pod only through `--env` at call time; the RunPod key only through the process
  environment. runpodctl's raw output is never printed or stored (a pod's JSON can carry its environment): only the
  fields in `SAFE_FIELDS`. An error line is masked before it is shown.
- **Scopes:** runpodctl v3.1.1 uses REST (`https://api.runpod.io/v2`) for pods, volumes, GPU types and billing;
  GraphQL only for `user`, serverless, the hub and template writes, none of which M6 uses. No GraphQL scope needed.
- **Trade-off:** measuring through the proxy includes a network hop a co-located app wouldn't have; the raw-request
  numbers show its size. A remote runner on the pod would remove it, but needs repository credentials on the pod.

## D-012: GitHub, the commit-email rewrite, and merges without branch protection (2026-11-27)

- **Context:** the first push to the new private repo `vamsialladev/stage11-draft-serving` was declined ("push
  declined due to email privacy restrictions"): every commit carried the private address. Branch protection and
  auto-merge aren't available for private repos on this account's plan (GitHub's 403).
- **Decisions (owner, 2026-11-27):** (1) rewrite the local history to the GitHub noreply address before the first
  push; keep an old-to-new map (`docs/commit-map.md`, `.json`) and point run records at the new hashes, keeping the
  old ones (`scripts/apply_commit_map.py`); (2) no branch protection for now: merge only through PRs with green
  GitHub Actions CI; (3) before any public release, move the sealed split's labels to a separate private store and
  add a CI check that fails if they appear in the public tree. They're in the history too, so a public release needs
  a fresh repository or a history rewrite without them.
- **Result:** 35 commits rewritten, every tree identical, 0 unmapped. Arm A's freeze unchanged (it hashes files,
  not commits).

## D-011: Local llama-server for behaviour only: pinned downloads, checked hashes (2026-11-27, M4)

- **Context:** the owner approved two downloads for M4's local behaviour tests: the llama.cpp Windows CPU build from
  the official ggml-org releases, and one small GGUF model.
- **Decision:** llama.cpp stable `v1.1.0`, which is build `b12774` (the release's `nightly-tag.txt`), asset
  `llama-b12774-bin-win-cpu-x64.zip`; Qwen2.5-1.5B-Instruct Q4_K_M from Qwen's own repo at revision `91cad511`.
  Both SHA-256 checked against the published digests; details in `docs/datasets-and-models.md`. Qwen2.5 over Qwen3 at
  this size: Qwen3's official GGUF repo offers only Q8_0 (1.83 GB); Qwen2.5 has the Q4_K_M the owner named, and the
  same tool-call format as arm C's model.
- **Results (behaviour, machine at 100% CPU from another session's tests throughout, both flagged):** tool calls
  parse through llama-server with the arm C adapter, sync and streaming (`get_stay` with the right argument, 0 parse
  failures). Overload drill run 1 FAILED check 6 (goodput 20% of capacity: a ~54 s backend stall, 4 requests hit
  their deadline); run 2 PASSED all six (goodput 195% of a capacity measured in a slow spell). Checks 1-5 held in
  both. Check 6 isn't decidable while the backend's speed swings ~2x; it's re-run on a quiet machine with the same
  criteria. Port 8081 was Docker's (another session), so llama-server uses 18181.

## D-010: Arm B: templates only for the engine's settled outcomes; an exact cache in front of the API (2026-11-27, M5)

- **Context:** the brief's arm B is "rules and templates with caching for routine intents, the API for the rest, no
  new AI". Stage 9's rules engine already decides every case's action and points; the model adds reading of
  unstructured messages (S9 `docs/arm-differences.md`).
- **Decision:** arm B is a `ModelProvider` (Stage 9's port), so it runs through the same loop, tools and validation
  as arm A. A request is routine when the member is confirmed, the engine found one stay, its action is one of
  seven settled outcomes, there's one message and no attachment, and none of seven flags is set
  (`arms/b_rules/rule.yaml`). Routine requests get an approved template filled only from the engine's own result
  (read through the `evaluate_eligibility` tool); everything else goes to arm A's provider through an **exact cache**
  keyed by the whole input (system prompt, every message and tool result, tool schemas).
- **Why exact, not semantic:** an exact key can't return an answer for a different case; a semantic cache can, and
  that's the cross-member risk the guardrails forbid. The shared caching platform is Stage 12.
- **Trade-off:** at this dataset's shape the cache rarely hits (each case is different); its value is repeated
  contacts and retries. Template wording is Stage 11's, not a client's approved copy: in a real engagement the
  support lead owns it (brief, question 10).
- **Result:** 14 unit tests, including every template passing Stage 9's own `problems_with` for all seven actions.
  The rule is checked on Stage 9's public dev and validation splits before arm B is frozen for the sealed split.

## D-009: The gateway answers overload early and explicitly (2026-11-27, M4)

- **Decision:** order of refusals: unknown key 401; per-key token bucket 429 with `Retry-After` (time to the next
  token); bounded queue in front of the backend's own capacity, 503 with `Retry-After` (expected wait for a slot) and
  `X-S11-Fallback: rules`; deadline 504 in the queue (the backend never sees the request) or upstream. A caller that
  disconnects cancels the backend call (the connection to the backend is closed, which is how llama-server and vLLM
  stop generating). Fallback: a second backend if configured, else 503 so Stage 9's loop keeps the rules result.
  Traces: `traceparent` passed on, one JSON line per request, never a body. Keys stored as SHA-256 only.
- **Why bounded, not elastic:** a GPU has a fixed number of generation slots; an unbounded queue turns overload into
  timeouts for everyone. A fast 503 lets the caller fall back at once.
- **Result:** 12 gateway tests on real 127.0.0.1 sockets; the overload drill at 3x measured capacity passed all six
  pre-declared checks on the simulated backend (`results/local/local-overload-fake-1`). Not yet run in front of
  llama-server: that needs two downloads the owner hasn't approved yet.
- **Found:** a new httpx client costs 1.7–3.4 s on this machine (SSL context and the Windows certificate store). The
  gateway and the arm C adapter keep one client; never build one per request.

## D-008: Arm C's harness needs the self-hosted model on Stage 9's price list (2026-11-27, planned for M6)

- **Context:** Stage 9's harness refuses a live model that isn't on `config/ai/hg-demo.yaml` (ENT-15).
- **Decision (to apply in M6, before the first GPU run):** add the self-hosted model at run time with a token price
  of $0, wrapped like D-005's module wrappers; GPU seconds are costed in Stage 11's ledger. Stage 9's files unchanged.

## D-007: Run integrity: a wrapper per paid run, and contaminated runs re-run, never dropped (2026-11-27, M2)

- **What happened:** (1) held-out run 1 overlapped Modern Standby (Kernel-Power 506 at 23:19:15, network cut 23:19:57,
  507 at 23:24:25 UTC): HO-xxx took 327.6 s and a call failed with `APIConnectionError`. (2) The app's keep-awake
  hold lets go when the session is idle, so the machine slept (Kernel-Power 42 at 00:03:31 UTC) during run 3.
  (3) Run 3 also died on a closed pipe (`| head` in my command) after its 287th paid call, writing nothing: $0.132829
  spent with no result.
- **Decision:** every paid run goes through `scripts/run_guarded.py`: it keeps Windows awake for that process
  (`SetThreadExecutionState`, system and display required; no setting changed), logs to a file instead of a pipe, and
  saves the run's power events from the System log beside its results. The arm's frozen code is untouched.
- **Contaminated requests:** flagged by a rule fixed before any re-run result: any request overlapping standby entry
  to exit plus 2 minutes (run 1: HO-xxx to HO-xxx). Those 5 cases are re-run cleanly
  (`live-a-heldout-r1-standby-rerun`); run 1 is reported both as recorded and with the re-run substituted, labelled.
  Wall times come from the spend ledger's millisecond stamps (`scripts/m2_report.py`), not from the manifest's
  `finished_at`, which includes the after-run probe and shifted the first estimate by seconds.
- **Lost spend:** run 3's $0.132829 stays in the ledger and in the report as spent without a result; it's re-run as
  `live-a-heldout-r3b`.
- **Would change it:** a remote runner (M6's pod) removes the laptop's power management from the measurement.

## D-001: Pin Stage 9 at `97f6b1f`, not at the commit its live results came from (2026-11-25, M1.5)

- **Context:** Stage 9's live held-out runs ran on `dd7ecb7` (run manifests). Its freeze file lists 121 files. At
  `97f6b1f` (current `main`), 27 of them differ, 3 of which shape the AI step: `app/ai/config.py`,
  `app/ai/harness.py`, `config/ai/hg-demo.yaml`. Their diffs since `dd7ecb7` add a model retirement-date check, an
  optional `AI_PROMPT` override (default still `arm_c_v1`), and tracing spans with no content. The prompt, tools,
  loop, validation, limits and prices are unchanged. Outside the AI step, the app runtime gained a circuit breaker
  around the model and a capacity check before an investigation is queued.
- **Options:** (a) pin `dd7ecb7`, the measured code; (b) pin `97f6b1f`, the code the owner has approved since.
- **Decision:** (b). Arm A is re-measured in M2 with Stage 11's definitions, so Stage 9's numbers are a reference
  either way, not a baseline. `97f6b1f` is what a client would deploy.
- **Trade-off:** Stage 9's 11.5 s p95 and $0.0017 per case come from slightly different code. Said wherever they're
  quoted.
- **Result:** `eval/stage9-pin.json` records LF-normalised hashes of every freeze-listed and AI-step file at the pin,
  with the 3 reviewed changes. `scripts/check_stage9_pin.py` fails on any drift or any unreviewed AI-step change;
  `tests/test_sealed_split.py` runs it.
- **Open for M2:** whether arm A goes through Stage 9's app runtime (circuit breaker on) or builds the provider
  directly (as Stage 9's benchmark runner did). Decided before M2's first live call, and the same for every arm.
- **Would change it:** a Stage 9 change to the loop, prompt, tools or validation that Stage 11 should measure.

## D-002: The sealed split uses the generator's registered quotas: 80 held-out + 30 stress (2026-11-25, M1.5)

- **Context:** the plan said "100 decision cases in held-out proportions". Stage 9's generator has fixed,
  pre-registered quotas per split (`seed_data/generator/generate.py`, `QUOTAS`): 80 held-out, 30 stress.
- **Options:** (a) 100 cases by editing the quotas (Stage 9 is read-only, so a copied and edited generator);
  (b) the registered 80 + 30 from a new seed.
- **Decision:** (b), seed [private seed] as declared in the plan.
- **Trade-off:** 80 cases make the 5 pp non-inferiority margin harder to decide; three paired runs per live arm
  narrow the interval. Stated in `targets.yaml`.
- **Result:** `eval/sealed/`: 80 held-out and 30 stress cases with labels, 13 attached documents and their truths.
  Composition equals Stage 9's held-out and stress quotas exactly. No request text matches any Stage 9 split.
  1 of 30 stress claimant numbers equals a v1 number; the two worlds are separate, so it's a different record.
  `eval/seal.py --verify` regenerates the split byte for byte.
- **Limit:** the same generator and phrase bank as Stage 9, so the wording is new text from familiar templates,
  not new kinds of message.
- **Would change it:** owner approval to grow the split, as a new experiment.

## D-003: Generate with Stage 9's locked environment, installed offline (2026-11-25, M1.5)

- **Context:** the generator needs `reportlab`, `pydantic` 2.14 and others; system Python has an older pydantic and
  no reportlab, and output bytes could depend on versions.
- **Decision:** `uv sync --frozen --offline` into `vendor/stage9/.venv` (git-ignored), from `uv.lock` at the pin.
  Every package came from the local uv cache: nothing was downloaded.
- **Result:** `python -m seed_data.generator verify` in that environment: "verify: identical" to Stage 9's committed
  v1 manifest. So the environment reproduces Stage 9's data before it made ours.

## D-005: Every arm runs through Stage 9's app runtime path, circuit breaker on (2026-11-26, M2; the owner's decision)

- **Context:** D-001 left open whether arm A uses Stage 9's app runtime (`app/services/assisted.py`
  `runtime_from_settings`: `GuardedModel(AnthropicModel, breaker_for("model:anthropic"))`) or a bare model client, as
  Stage 9's benchmark runner did (`evaluations/run.py` `runtime_for`, no breaker).
- **Decision (owner, 2026-11-26):** the app runtime path, breaker on, for **every arm**. Arm A is the current path as
  is, and draft-ready time includes everything an agent waits for.
- **What "the path" is, concretely:** the case is loaded (`benchmarks/intake.py` `load_case`), the agent asks for an
  investigation (`conventional.start_investigation`: the capacity check and the job queue), the worker claims the job
  (`app/worker.py`), and the job handler runs S9-B's rules engine, any image reading, the context, the tool loop with
  validation and one repair, the engine again if the model picked stays, and stores the draft
  (`assisted.investigate_case`). **VDR ends when that handler returns**, with the draft stored and visible.
- **How the runtime is built:** the provider is wrapped exactly as `runtime_from_settings` wraps it (same class, same
  breaker registry, so one breaker per process), with the spending caps from the same settings. Stage 11 adds only
  outer wrappers: a spend guard (its own ledger and caps) and a timing wrapper. A mock run uses the same wrapping
  around Stage 9's `RulesMockModel`, so the code path is identical.
- **Timing breakdown per request:** `model` (each provider call), `retrieval` (each customer-system read through the
  `CustomerSystems` port, and each policy search), `validation` (`problems_with`), and `other` (the rest of the
  handler: engine logic, context, database writes), plus `queue` (request to handler start). Parallel tool reads are
  counted as the union of their intervals, so no time is counted twice. Model-only latency is reported on its own.
- **How it's measured without editing Stage 9:** the provider and the `CustomerSystems` factory are injected (Stage 9
  takes them as arguments); the investigation handler is wrapped in the worker's handler table; `search_policy`,
  `start_investigation` and `problems_with` are wrapped at their module attribute for the length of a run and
  restored after (a test checks the restore). Stage 9's files are unchanged (the pin check still passes).
- **Trade-off:** the breaker can open under provider failures and turn requests into fallbacks: that is the real
  behaviour and is reported (draft rate, stop reasons). Stage 9's benchmark numbers came from the bare client, so
  they stay a reference only.
- **Would change it:** a reason to measure model serving alone; then it's a separate, labelled measurement.

## D-006: Load runs use one process per worker, and stop when the harness measures itself (2026-11-26, M2)

- **Context:** the first load driver ran workers as threads in one process. On mock with a fixed 0.5 s simulated
  model delay, model time stayed flat (about 1.5 s) while retrieval grew with concurrency: 1.6 s at 1, 3.8 s at 2,
  7.9 s at 4, 21 s at 8 (runs `mock-sim-sweep-4`, `-5`). The mock customer API runs in process and is CPU-bound, so
  threads queued on Python's interpreter lock: the harness was measuring itself. Building worlds in parallel threads
  also crashed (Alembic's process-global context: `KeyError: 'config'`, an SQLite error, once a segfault).
- **Decision:** each worker is its own OS process (as each Stage 9 worker is), with its own databases, provider and
  circuit breaker; the spend budget is shared memory, so a cap holds across processes. A step of the capacity sweep is
  **harness-bound** when one customer-system read takes more than 1.5× its time at the first step; the sweep stops
  there. Every run also records a **machine probe** (30 identical member reads before and after).
- **Evidence:** with processes, one read's median was 199 ms at 1 worker and 220 ms at 2, then 480 ms at 4
  (`mock-sim-sweep-proc-2`): about 2 workers is this laptop's clean limit. A controlled check timed the same reads in
  the parent and in a child process: equal within a round (31.7 vs 33.5 ms), but about 40% slower in both a few
  minutes later. So the process isn't the cost; the machine's speed varies (other sessions share it).
- **Trade-off:** local capacity numbers stop at about 2 workers. Higher concurrency is measured in M6, with the load
  generator on the GPU box.
- **Open:** one worker process failed once with `OSError: [WinError 6] The handle is invalid` (`mock-sim-sweep-proc-1`,
  concurrency 2) and didn't repeat in the next runs. Workers now return their traceback; a run with a worker error is
  marked interrupted and never extrapolated.

## D-004: The owner's wording sample: the same 30 cases for every arm (2026-11-25, M1.5)

- **Context:** the owner labels reply wording blind, 30 drafts per arm (Stage 9 `qa_rubric.md`, `member_message`).
- **Decision:** one set of 30 held-out case IDs for all four arms (A, B, C config 1, C config 2), drawn with seed
  1123 by round robin over first scenarios, so 30 scenarios are each represented once where possible. 120 drafts in
  all, shown in one shuffled order with arm labels hidden.
- **Rules:** if an arm has no validated draft for a sampled case, that's recorded as "no draft", not replaced by
  another case. Arm B's templates may be recognisable, so blinding is imperfect there; reported, not hidden.
- **Result:** `eval/sealed/wording_sample.json`, sealed with the split, before any output exists.
