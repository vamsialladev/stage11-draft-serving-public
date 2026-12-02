# Video script: Stage 11, self-host or API? (about 2:00)

> Conversational, first person, plain words. Simulated engagement, synthetic data; say it on screen and out loud. If
> an AI voice narrates, the video is labelled "AI-narrated" on the title card and in a corner label throughout (portfolio rule). My own
> recording replaces it when I make one. Every number said is on screen or in the file named below.

Recorded from the case study (https://vamsialla.com/projects/support-draft-serving.html) and the live Serving
Decision Explorer (https://stage11-serving-explorer.streamlit.app). No model is called; the explorer reads stored
results only.

## Shot list

| Time | On screen | What I say |
|---|---|---|
| 0:00–0:03 | Title card: "Support Draft Serving", "AI-narrated" | (no voice) |
| 0:03–0:23 | Case study, title and lede | "A loyalty support team gets 'my points are missing' cases, and an AI step drafts each reply. The question was how to serve it: an API, templates plus the API, or a model on our own GPU. It's a simulated hotel group, and all the data's made up." |
| 0:23–0:40 | Case study, 02, the results table | "I measured them on the same eighty sealed cases, three runs each, with the pass rules written down first. Templates plus the API matched the API alone: seventy-eight of eighty, no false approvals, at about a third of the cost." |
| 0:40–1:00 | Case study, arm C rows, then 03, the safety finding | "The self-hosted model never got that far. It had to draft eighteen of twenty dev cases. It drafted sixteen, and seventeen on a faster GPU. On both, it made the same mistake: two stays matched 'sometime in October', and it credited both." |
| 1:00–1:05 | The explorer loads | "So I built a small app over the stored results." |
| 1:05–1:15 | Explorer: 2 properties, templates + API, steady | "Pick a fleet size, a serving option and a traffic pattern. Templates plus the API: a draft in about a second, for well under a tenth of a cent." |
| 1:15–1:21 | The first Source button, open | "Every number has a source. Click it, and it names the results file and the field." |
| 1:21–1:38 | One L40S, around the clock | "Now one L40S, on around the clock, at two properties. About eight hundred dollars a month, over a thousand times the API's cost per case. That's a projection, and it's labelled. And it fails the ninety percent rule." |
| 1:38–1:47 | Bursts: draft times say "not measured" | "Under bursts, its times say 'not measured', because it only ever ran one case at a time. A gap beats a guess." |
| 1:47–1:53 | "How we measured this", open | "This panel says how it was measured, and links every decision record." |
| 1:53–2:00 | Case study, 07, the spend table | "All of it cost under five dollars, against a sixty-dollar cap, my own mistakes included." |
| 2:00–2:07 | The public address loading, then the app | "The explorer's live, with no sign-in. The link's below, and so is the code." |

Times are approximate; the recording sets each step to its narration.

## Tested inputs

In the explorer: Properties **2**; Serving option **Templates + API**, then **Self-hosted Qwen3-8B, one L40S GPU**;
GPU switched on **Around the clock**; Traffic pattern **Steady**, then **Bursts: a peak-day burst, one worker**.
Expected on screen: templates + API $0.00056 per case and 1.05 s p50; one L40S around the clock $2.49 per case,
$795.70 a month (1,407× the API), 17/20 case success on dev cases, 85% (17/20): fail; under bursts, "not measured".

## Numbers said out loud, and where they come from

- Eighty sealed cases, three runs, 78/80, no false approvals, about a third of the cost ($0.00056 against $0.00177),
  about a second (1.05 s p50): `docs/m5-arm-b-report.md`, `results/compare/a-vs-b-heldout.json`.
- Eighteen of twenty (the 90% rule), sixteen on the L4, seventeen on the L40S, the October false approval on both:
  `docs/m6-arm-c-report.md`, `docs/m6x-faster-gpu-report.md`, `docs/decisions.md` (D-019, D-021, D-024).
- About eight hundred dollars a month, over a thousand times the API per case ($795.70, 1,407×):
  `scripts/serving_cost_model.py` (a projection; the explorer imports it).
- "Not measured" under bursts: arm C was only run one case at a time (`docs/explorer.md`, "Where each number comes
  from").
- Under five dollars of sixty: `docs/spend.md` ($4.89 total).

## AI narration (used in docs/video/demo-ai-voice.mp4)

Until I record my own voice, the demo video (2:05) is narrated by an AI voice (Kokoro `af_heart`, local) and labelled "AI-narrated" on screen and here. It was recorded from the case study (local preview of the published version) and the live Serving Decision Explorer with Playwright; the captions are the narration, timed to the voice. `/` marks a pause.

| Step | Narration |
|---|---|
| intro | A loyalty support team gets 'my points are missing' cases, / and an AI step drafts each reply. / The question was how to serve it: / an API, templates plus the API, or a model on our own GPU. / It's a simulated hotel group, and all the data's made up. |
| results | I measured them on the same eighty sealed cases, three runs each, / with the pass rules written down first. / Templates plus the API matched the API alone: / seventy-eight of eighty, no false approvals, / at about a third of the cost. |
| selfhost | The self-hosted model never got that far. / It had to draft eighteen of twenty dev cases. It drafted sixteen, / and seventeen on a faster GPU. / On both, it made the same mistake: / two stays matched 'sometime in October', and it credited both. |
| app | So I built a small app over the stored results. |
| explorer | Pick a fleet size, a serving option and a traffic pattern. / Templates plus the API: a draft in about a second, / for well under a tenth of a cent. |
| source | Every number has a source. / Click it, and it names the results file and the field. |
| gpu | Now one L40S, on around the clock, at two properties. / About eight hundred dollars a month, / over a thousand times the API's cost per case. / That's a projection, and it's labelled. / And it fails the ninety percent rule. |
| burst | Under bursts, its times say 'not measured', / because it only ever ran one case at a time. / A gap beats a guess. |
| method | This panel says how it was measured, / and links every decision record. |
| spend | All of it cost under five dollars, against a sixty-dollar cap, / my own mistakes included. |
| live | The explorer's live, with no sign-in. / The link's below, and so is the code. |
