# Video script: Stage 11, self-host or API? (about 2:30)

> Conversational, first person, plain words. Simulated engagement, synthetic data; say it on screen and out loud. If
> an AI voice narrates, the video is labelled "AI-narrated" (portfolio rule). My own recording replaces it when I make
> one. Every command below was run and its output matches what's said (`docs/verification-log.md`).

## Shot list

| Time | On screen | What I say |
|---|---|---|
| 0:00–0:15 | Case study page, title and lede | "A support team drafts replies to 'my points are missing' cases with an AI step. The question this time wasn't whether it works. It was how to serve it: an API, rules and templates, or a model on our own GPU. It's a simulated hotel group, and all the data is synthetic." |
| 0:15–0:35 | README, "At a glance" | "I measured three ways on the same 80 sealed cases, three runs each. Rules for what counts as a pass were written down before any result. That matters later." |
| 0:35–1:00 | `docs/m5-arm-b-report.md`, the first table | "The winner is a mix. A router sends routine cases to a template filled from the rules engine's own answer, with no model at all, and everything else to the API. Same quality as the API alone: 78 out of 80, every run, no false approvals. About a third of the cost. And most guests wait about a second instead of ten." |
| 1:00–1:25 | `docs/m6x-faster-gpu-report.md`, "The verdict" and DV-008 | "Self-hosting failed. Qwen3-8B on an L4 drafted 16 of 20, and the rule was 18. So I tried a faster GPU, an L40S. Speed was fixed; quality wasn't. And on both cards it made the same mistake: a member said 'sometime in October', two stays matched, and instead of asking which one, it credited both." |
| 1:25–1:50 | Terminal: the cost model command and its break-even table | "Even if it had passed, the money doesn't work. A GPU bills by the hour; this workload is small and peaky. At two properties one L40S costs over a thousand times the API per case. That's a projection, and the assumptions are printed under the table." |
| 1:50–2:10 | `docs/m5-arm-b-report.md`, "Rule v3" table | "The template route had its own gap. When a guest asked about a colleague's points, the reply just ignored the question. Now it says, politely, that we can only discuss your own account. I wrote that rule down first, tested it on public data, then had one second look at the sealed cases. Seven of seven declined, quality unchanged." |
| 2:10–2:25 | Terminal: `python -I scripts/check_no_sealed.py .` → clean | "This repo is a public snapshot. The sealed cases stay private, and CI fails if any of them ever shows up here." |
| 2:25–2:35 | `docs/spend.md`, the caps table | "Total spend for all of it: under five dollars against a sixty-dollar cap. Links are below." |

## Tested inputs

```powershell
vendor/stage9/.venv/Scripts/python.exe scripts/serving_cost_model.py --scenarios --gpu L4=0.69:live-c2-dev-1:m6-c2-raw-1 --gpu L40S=1.09:live-c2-l40s-dev-1:m6x-c2-l40s-raw-2
```

```powershell
vendor/stage9/.venv/Scripts/python.exe -I scripts/check_no_sealed.py .
```

Expected: the cost tables of `results/local/cost-model-2026-11-30.md`; then `check_no_sealed: clean (no sealed
sentence, label file or private seed)`.

## Numbers said out loud, and where they come from

- 78/80, 0 false approvals, about a third of the cost, about 1 s against 10 s: `docs/m5-arm-b-report.md`.
- 16 of 20 (L4), the L40S result, the October false approval: `docs/m6-arm-c-report.md`,
  `docs/m6x-faster-gpu-report.md`. The rule was a draft rate of at least 90% (18 of 20).
- Over a thousand times the API per case at two properties (1,407× always-on): `results/local/cost-model-2026-11-30.md`.
- 7 of 7 declined: `docs/m5-arm-b-report.md`, "Rule v3".
- Under five dollars of sixty: `docs/spend.md` ($4.89 total).
