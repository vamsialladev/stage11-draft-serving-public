# Stage 11: Support Draft Serving — self-host or API?

Measured three ways to serve an AI support-drafting step on the same sealed cases. An API model plus template
routing gave the same quality as the API alone, for about a third of the cost. A self-hosted open model failed its
quality rule on two GPUs.

> **Simulated engagement, synthetic data.** A fictional hotel group (Beach Resort, Mountain Lodge); no real customers,
> users or savings. Stage 11 of one simulated client engagement on [vamsialla.com](https://vamsialla.com).
>
> **This is a published snapshot of a private working repository.** The sealed comparison split (80 held-out + 30
> stress cases and their labels), its seed, and every per-case file from runs on it stay private, so nothing here can
> be tuned toward them. Sealed runs keep their manifests and summaries. Held-out and stress case IDs are written as
> `HO-xxx` / `ST-xxx`. `scripts/check_no_sealed.py` fails CI if sealed data ever appears. History starts at this
> snapshot.

<!-- DEMO-VIDEO -->
<!-- AI-NARRATED-DEMO:START -->
<a href="https://vamsialla.com/projects/support-draft-serving.html#demo"><img src="docs/video/demo-ai-voice.jpg" alt="Demo video, AI-narrated: the Stage 11 case study's results, the self-hosted model's failed quality rule, the live Serving Decision Explorer with a cited source, one L40S projected at over a thousand times the API's cost per case, and the spend table" width="720"></a>

**Demo video (2:05, AI-narrated):** [watch it with sound on vamsialla.com](https://vamsialla.com/projects/support-draft-serving.html#demo) (GitHub can't play MP4 files from a repo) · [download the MP4](docs/video/demo-ai-voice.mp4) · captions burned in ([text](docs/video/demo-ai-voice.srt)). The narrator is an AI voice (Kokoro); my own-voice version will replace it.
<!-- AI-NARRATED-DEMO:END -->

**Try it live:** [Serving Decision Explorer](https://stage11-serving-explorer.streamlit.app/), the stored results as a
small app: pick a fleet size, a serving option and a traffic pattern; every number shows its source file. Free
hosting: it may take about 30 seconds to wake.

## At a glance

| | |
|---|---|
| Problem | Stage 9's support workflow drafts a reply for every missing-points case. How should that AI step be served: hosted API, rules and templates, or a self-hosted model? |
| Solution | **Arm B:** a deterministic router sends routine requests to approved templates filled from the rules engine, and the rest to Claude Haiku 5.5 through an exact cache. |
| Measured quality | 78/80 sealed held-out cases right in each of 3 runs, the same as the API alone; 0 false approvals; non-inferior by paired bootstrap |
| Cost | $0.00056 per case against $0.00177 (API alone); draft median 1.05 s against 9.95 s |

## The problem

Stage 9 showed an AI step helps the loyalty team answer "my points are missing" cases. But serving it has a price and
a wait. A hosted API bills every case. Templates cost nothing but can't read unusual messages. A self-hosted model
keeps case text in-house but bills by the hour. The client needed a decision backed by measurement, not opinion.

## What it does

- **Arm A:** Stage 9's AI step unchanged, on Claude Haiku 5.5 through the API.
- **Arm B:** a router (`arms/b_rules/`) picks routine requests: member confirmed, one stay, a settled engine action,
  one message, no flags. Those get a template filled only from the engine's result and validated by Stage 9's own
  checks. The rest goes to arm A's provider behind an exact-match cache. Rule v3 adds a polite privacy decline when a
  guest asks about another member.
- **Arm C:** Qwen3-8B on vLLM on one RunPod GPU (`arms/c_selfhost/`), through the same app path.
- **The harness** (`bench/`, `s11/`): every arm runs through Stage 9's app path with the circuit breaker on. Runs are
  timed per request, guarded against a busy or sleeping machine, and checked against frozen arm hashes.
- **The Serving Decision Explorer** (`explorer/`): a small Streamlit app over the stored results. Pick a number of
  properties, a serving option and a traffic pattern. It shows cost per case and per month, draft times, case success,
  false approvals, the 90% quality rule and a recommendation, each with its source file one click away. Monthly costs
  are labelled projections. It calls no model and needs no key. Live at
  [stage11-serving-explorer.streamlit.app](https://stage11-serving-explorer.streamlit.app/). How it's built:
  [docs/explorer.md](docs/explorer.md).

## Architecture

```mermaid
flowchart LR
  Q[Support case] --> E[Stage 9 rules engine]
  E --> R{Arm B router}
  R -- routine --> T[Template from the engine's result]
  R -- everything else --> C[Exact cache]
  C -- miss --> A[Claude Haiku 5.5 API]
  T --> V[Stage 9 validation]
  A --> V
  V --> D[Draft for staff approval]
```

Staff approve every credit; the model and the templates only propose. Components, the request sequence and a GPU
session: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md). Every choice: [docs/decisions.md](docs/decisions.md) (D-001 to D-026).

## Results

| Arm (sealed held-out, 80 cases a run) | Case success | False approvals | Draft wait p50 / p95 | Cost per case |
|---|---|---|---|---|
| A: API (3 runs) | 78/80 each | 0 | 9.95 s / 15.8 s | $0.00177 |
| B: templates + API + cache (3 runs) | 78/80 each | 0 | 1.05 s / 11.6 s | $0.00056 |
| B, rule v3 (second look, 1 run) | 78/80 | 0 | 1.27 s / 12.4 s | $0.00051 |
| C: Qwen3-8B, L4 (dev, 20) | 17/20 | 1 | 28.0 s / 49.0 s | dev rule failed |
| C: Qwen3-8B, L40S (dev, 20) | 17/20 | 1 | 11.5 s / 18.8 s | dev rule failed |

- **Arm B against arm A** (paired over 3 runs, 10,000 resamples, seed 11): case success +0.0 pp [0, 0], drafts
  +0.8 pp [−0.8, +2.5]. Both are within the margins fixed before the runs.
- **Arm C** never reached the sealed split. Its dev rule (at least 90% drafts) was fixed before any result. It made
  80% on the L4 and 85% on the L40S. On both GPUs it made **the same false approval**: it credited a stay the member
  never claimed instead of asking which one.
- **Neither arm meets the 6 s p95 target.** The slow tail is the API share.

**Business value (projection, not a result):** at this workload's volume, one self-hosted L40S would cost 23× to
1,407× the API per case with sequential capacity, or 12× at 100 properties in the saturated best case
(`scripts/serving_cost_model.py --scenarios`; table in `docs/m6x-faster-gpu-report.md`). Arm B cuts the API bill by about two thirds.
For 2 properties that's under a dollar a month, but the rate scales with volume. A pilot would measure cost per
correct draft and the share of drafts staff send unedited.

## Design at scale

- **Model choice:** Claude Haiku 5.5, the portfolio default. It held quality at the lowest cost measured; the open
  model failed the quality rule.
- **PII and tenant isolation:** Stage 9 redacts secrets and contact details before any model call. Templates use only
  the engine's values for the case's own member. Rule v3 declines questions about other members.
- **10K → 1M users:** the API share scales with the provider's rate limits (the sweep found no 429 at 4 workers).
  The first thing to break is the single queue worker per process. **Roadmap:** more workers behind the gateway's
  bounded queue (`gateway/`, built and tested locally).
- **Monitoring:** per-request VDR, draft rate, fallbacks, spend ledger; the guardrail counters (false approvals,
  cross-member suspects). **Roadmap:** alerts on VDR p95 and draft rate; shadow and canary before any switch.
- **Failure modes and rollback:** a template that fails validation falls back to the API. API errors fall back to
  the rules result. Arm A is the rollback for everything.

## Run locally (Windows)

The tests need Stage 9's public repo pinned in `vendor/stage9` (see `.github/workflows/ci.yml`):

```powershell
git clone https://github.com/vamsialladev/loyalty-support-modernization.git vendor/stage9
git -C vendor/stage9 checkout 97f6b1fc3a973bbe3add90bc29b6a6df9206c4cc
```

```powershell
cd vendor/stage9; uv sync --frozen --no-default-groups --group data --group api --group dev; cd ../..
```

```powershell
vendor/stage9/.venv/Scripts/python.exe -m pytest
```

```powershell
python -I scripts/check_no_sealed.py .
```

Or in Docker (CI builds the image and runs the tests inside it):

```powershell
docker build -t stage11-draft-serving .
```

```powershell
docker run --rm stage11-draft-serving
```

Live runs need an API key in `.env` (see `.env.example`) and the private sealed split; mock runs work on Stage 9's
public splits.

The Serving Decision Explorer needs only Streamlit, not Stage 9:

```powershell
py -3.12 -m venv .venv; .venv\Scripts\python -m pip install -r explorer/requirements.txt "pytest~=8.4"
```

```powershell
.venv\Scripts\python -m streamlit run explorer/streamlit_app.py
```

```powershell
.venv\Scripts\python -m pytest explorer/tests
```

## Limitations and roadmap

- Synthetic cases from Stage 9's generator; the wording isn't new to the system.
- 80 held-out cases decide margins of about 5 points, no finer.
- Template and decline wording is Stage 11's, not a support lead's approved copy.
- The privacy detector is a word list; other phrasings or languages slip past it.
- **Roadmap:** serving modes (streaming, async) for the API share; shadow, canary and rollback drills; a re-measure
  with client-approved wording.

## Skills demonstrated

| FDE skill | Where it shows |
|---|---|
| Decision under measurement | Pre-registered rules and margins in `docs/decisions.md` before every run |
| Evaluation design | Sealed split, paired bootstrap, guardrails, run integrity (`bench/`, `scripts/compare_arms.py`) |
| Cost modelling | `scripts/serving_cost_model.py`, labelled projections |
| GPU operations | `scripts/m6_pod.py`: capped sessions, watchdog, teardown proof, a self-diagnosing pod |
| Honest reporting | Failures and wrong guesses kept: `docs/m6-arm-c-report.md`, `docs/m6x-faster-gpu-report.md` |

## Security, changes and documentation

- [SECURITY.md](SECURITY.md): the threat model and the OWASP LLM Top 10 mapping
- [CHANGELOG.md](CHANGELOG.md)
- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) · [docs/plan.md](docs/plan.md) · [docs/decisions.md](docs/decisions.md)
- Reports: [arm A](docs/m2-arm-a-report.md) · [arm B](docs/m5-arm-b-report.md) · [arm C](docs/m6-arm-c-report.md) ·
  [faster GPU](docs/m6x-faster-gpu-report.md)
- [docs/spend.md](docs/spend.md) · [docs/verification-log.md](docs/verification-log.md) ·
  [docs/VIDEO_SCRIPT.md](docs/VIDEO_SCRIPT.md) · [docs/public-snapshot-plan.md](docs/public-snapshot-plan.md)

Author: Vamsi Alla ([vamsialla.com](https://vamsialla.com)). Current title: Senior Software Engineer. License: MIT.
