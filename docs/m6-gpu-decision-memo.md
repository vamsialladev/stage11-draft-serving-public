# M6 decision memo: rent the GPU on RunPod or Cloud Run? (needs the owner's approval)

> Simulated engagement, synthetic data. Written 2026-11-27. **Nothing is provisioned and nothing is spent.** Prices
> are from the providers' pages and search results read 2026-11-23 and 2026-11-27, re-read on the day of
> provisioning. Commands are from the official docs read 2026-11-27. Costs are **estimates**.

## Approval checklist (yes / no)

| # | Decision | Yes / No |
|---|---|---|
| 1 | GPU provider: **RunPod for the 17.5 benchmark hours**, plus **one ~3 h Cloud Run cold-start test** | |
| 2 | Spend: up to **$22** of the $40 GPU cap for M6, M6b, M7 and M9 (estimate $17–22) | |
| 3 | You add a **$20 prepaid RunPod balance**, auto-recharge off, and create the API key in RunPod's console | |
| 4 | You create a **new Google Cloud project** for Stage 11 with a **$10 Cloud Run spend cap** (never Stage 9's demo project) | |
| 5 | Model: **Qwen3-8B** (Apache-2.0), served by vLLM with the `hermes` tool parser | |

## The decision in one paragraph

Arm C needs about 17.5 GPU-hours on one NVIDIA L4 to be measured fairly against arms A and B. **RunPod costs about
half as much per hour, stops by itself when its prepaid balance runs out, and lets the load generator run next to
the GPU.** Cloud Run is the only place to test the one idea that could make self-hosting competitive at this
client's volume: a GPU that scales to zero between requests. So: RunPod for the benchmark, Cloud Run for one short
cold-start test. Total estimate **$17–22**, about half the GPU cap.

## Why the question matters (from M1 and M2)

- Arm A today: about $0.0018 per case, **p95 15.5 s** to a validated draft, 0 of 240 drafts within 6 s (M2,
  `docs/m2-arm-a-report.md`). Its time is mostly the model: about 3.4 calls one after another.
- At 320 requests a month, arm A's model bill is about **$0.58 a month**; an always-on L4 costs about $500 a month on
  RunPod ($0.69 × 730 h) or $770–1,040 on Cloud Run (estimate). Self-hosting can't win on cost here unless it sleeps between requests, or volume is far larger.
- Arm B, for comparison: about **$0.00052 per case** (28% of requests go to the API; estimate from Stage 9's live
  costs of the same 28 dev cases; routing from `results/mock/mock-b-dev-m5v2`).
- So arm C must justify itself on **latency** (faster per call, and a self-hosted model can stream), on **control**
  (data never leaves the group's infrastructure), or at **much higher volume**. M6 measures the first; the memo for
  M9 states the volume where it would pay.

## Options

| | **A. RunPod, L4, Secure Cloud** | **B. Cloud Run, L4, us-central1** | **C. Both (recommended)** |
|---|---|---|---|
| Price | ~$0.69/h per GPU, per-second billing | GPU $0.67/h (non-zonal) + CPU and memory: ≈ $1.05/h at 4 vCPU/16 GiB, ≈ $1.42/h at 8 vCPU/32 GiB (Tier 1, instance-based) | RunPod for 17.5 h, Cloud Run for ~3 h |
| 17.5 h | ≈ $12.10 + volume storage ≈ $1–3 = **$13–15** | ≈ $18–25 + image storage ≈ $2 = **$20–27** | $13–15 + $4–7 = **$17–22** |
| Hard stop | Prepaid balance, auto-recharge off | Spend-cap budget ("isn't instant", Stage 9's `docs/hosting-cloud-run.md`) | Both |
| Quota | none | 3 L4 granted on first deploy (non-zonal) | |
| Can test scale-to-zero | no | **yes** | yes |
| Load generator beside the GPU | yes (the pod's own CPUs) | no (Cloud Run serves requests; the generator would run elsewhere) | yes, on RunPod |

## Risks and how each is handled

| Risk | Handling |
|---|---|
| **A pod left running** | Every session ends with `runpodctl pod delete` and `runpodctl pod list --all` as proof, logged in `docs/spend.md`; the prepaid balance caps the damage. *Stopping* isn't enough: a stopped pod still bills its volume |
| **Cloud Run spend cap lags** | The cap "isn't instant"; max instances 1, min 0, and the test is a few hours, so the worst overshoot is small |
| **Malformed tool-call JSON** (reported for some Qwen3 sizes with the hermes parser) | The adapter counts parse failures; Stage 9's validation turns a bad call into a visible fallback; config 2 is the last try, and arm C is reported as it is |
| **Thinking mode slows answers** | Config 1 keeps the model's default; config 2 turns thinking off (the exact switch is read from the model card first) |
| **Cold start dominates** | That's the measurement on Cloud Run: time from zero instances to the first validated draft, reported as is |
| **An exposed endpoint** | vLLM starts with `--api-key` and sits behind the M4 gateway; nothing is served without a key; synthetic data only |
| **Price drift** | Prices re-read on the day; every session's actual cost recorded against the estimate |
| **The laptop measuring itself** (M2) | The load generator and Stage 9's mock API run on the pod, not the laptop |

## Recommendation

**Option C.** Approve the checklist above; I'll then (1) pin the vLLM image tag and the model revision in a decision
record, (2) add the self-hosted model to Stage 9's price list at run time at $0 per token (D-008), (3) run the
offline dry run against the local llama-server first, then (4) provision RunPod, run config 1 and config 2, tear
down with proof, and (5) run the Cloud Run cold-start test last.

## Exact commands (only after approval)

RunPod (flags as on https://docs.runpod.io/runpodctl/reference/runpodctl-pod):

```powershell
runpodctl pod create --name s11-vllm-c1 --gpu-id "NVIDIA L4" --gpu-count 1 --cloud-type SECURE --image vllm/vllm-openai:<tag pinned in the decision record> --container-disk-in-gb 40 --volume-in-gb 60 --ports "8000/http,22/tcp" --docker-args "--model Qwen/Qwen3-8B --enable-auto-tool-choice --tool-call-parser hermes --api-key <from RunPod's secret store>"
```

```powershell
runpodctl pod list
```

Teardown and proof:

```powershell
runpodctl pod delete <POD_ID>
```

```powershell
runpodctl pod list --all
```

Cloud Run (flags as on https://docs.cloud.google.com/run/docs/configuring/services/gpu; the zonal-redundancy flag is
checked with `gcloud run deploy --help` first):

```powershell
gcloud run deploy s11-vllm --image <Artifact Registry image> --region us-central1 --gpu 1 --gpu-type nvidia-l4 --no-gpu-zonal-redundancy --cpu 4 --memory 16Gi --min-instances 0 --max-instances 1 --no-cpu-throttling --port 8000 --no-allow-unauthenticated
```

Teardown and proof:

```powershell
gcloud run services delete s11-vllm --region us-central1 --quiet
```

```powershell
gcloud artifacts docker images delete <image> --delete-tags --quiet
```

```powershell
gcloud run services list --region us-central1
```

## Planned GPU hours (estimate)

| Milestone | What | Hours |
|---|---|---|
| M6 config 1 | pod up and model download 0.5, capacity sweeps 1, sealed held-out ×3 with the loop on the pod 1.5, burst, 100-property and sweep 2 | 5.0 |
| M6 config 2 | the same, without the setup | 4.5 |
| M6b | streaming mode for arm C | 2.0 |
| M7 | shadow, canary with a degraded v2, rollback drill | 3.0 |
| M9 | re-measure the chosen arm | 3.0 |
| **Total RunPod** | | **17.5** |
| Cloud Run | cold-start and scale-to-zero test | ~3 |

## Sources

- RunPod CLI: https://docs.runpod.io/runpodctl/reference/runpodctl-pod · Pods: https://docs.runpod.io/pods/manage-pods ·
  L4 price: https://www.runpod.io/gpu-models/l4
- Cloud Run GPUs: https://docs.cloud.google.com/run/docs/configuring/services/gpu · Pricing: https://cloud.google.com/run/pricing
- vLLM tool calling: https://docs.vllm.ai/en/stable/features/tool_calling.html
