# Architecture

> Simulated engagement, synthetic data. Stage 11 doesn't change Stage 9's workflow. It swaps **how the AI step is
> served** behind Stage 9's own model port, then measures every option through Stage 9's real app path (D-005).

## The system

```mermaid
flowchart TB
  subgraph S9["Stage 9 (pinned at 97f6b1f, unchanged)"]
    Q[Queue and worker] --> RE[Rules engine: eligibility, points]
    RE --> LOOP[AI loop: tools, max 6 turns, 60 s deadline]
    LOOP --> VAL[Validation: action, points, citations must match the engine]
    VAL --> APR[A person approves any credit]
    LOOP -. model port .-> PORT((ModelProvider))
  end
  PORT --> A["Arm A: Claude Haiku 5.5 (API)"]
  PORT --> B["Arm B: router"]
  B -- routine --> T["Template from the engine's result (no model)"]
  B -- everything else --> X[Exact cache] --> A
  PORT --> C["Arm C: Qwen3-8B on vLLM (one RunPod GPU)"]
  subgraph H["Stage 11 harness"]
    D[bench/driver.py: sequential, load, sweep] --> Q
    D --> R["results/: manifest, per-case files, summary"]
    G[run_guarded.py: quiet start, kept awake, flags] --> D
    F[s11/freeze.py: arm hashes, clean tree] --> D
    SP[s11/spend.py: ledger and run limits] --> D
  end
```

## Components

| Component | What it does | Code |
|---|---|---|
| Arm A | Stage 9's Anthropic adapter, unchanged, timed per turn | `arms/a_api/`, `s11/runtime.py` |
| Arm B router | Routine = member confirmed, one stay, a settled engine action, one message, no flag (`rule.yaml`) | `arms/b_rules/router.py` |
| Arm B templates | Filled only from the engine's `evaluate_eligibility` result; pass Stage 9's validation | `arms/b_rules/templates.py` |
| Arm B provider | Routes per run; exact cache in front of the API; hands a template run to the API if the engine tool fails; rule v3 privacy decline | `arms/b_rules/provider.py` |
| Arm C adapter | OpenAI-compatible client for vLLM: tool calls, streaming, timeouts | `arms/c_selfhost/openai_compat.py` |
| Driver | Runs a split (sealed or Stage 9's public `s9v1`) in sequence, as Poisson load, or as a concurrency sweep; writes `results/` | `bench/driver.py`, `bench/profiles.py` |
| Report | Draft-ready time (VDR), draft rate, turn timing, guardrails, cost per correct draft | `bench/report.py` |
| Comparison | Arm against arm A, paired by run, with bootstrap intervals and guardrails | `scripts/compare_arms.py` |
| Run integrity | Waits for a quiet machine, keeps it awake, flags sleep and load | `scripts/run_guarded.py` |
| Freeze | Hashes everything that decides an arm's behaviour; a sealed run refuses if anything changed | `s11/freeze.py` |
| Spend guard | A ledger row per call; a run stops at its limit | `s11/spend.py` |
| Gateway | Local FastAPI front door: auth, rate limit, bounded queue (429/503 with Retry-After), deadline, cancel | `gateway/` |
| GPU sessions | Capped RunPod pods: Secure Cloud only, watchdog, teardown proof, self-diagnosing mode | `scripts/m6_pod.py`, `scripts/m6_diag.py` |
| Cost model | API against self-hosted cost per case at 2, 20 and 100 properties (projections) | `scripts/serving_cost_model.py` |

## One request, step by step (arm B)

```mermaid
sequenceDiagram
  participant W as Stage 9 worker
  participant L as AI loop
  participant P as Arm B provider
  participant E as Rules engine tool
  participant API as Claude Haiku 5.5
  W->>L: case + engine's result (opening message)
  L->>P: complete(opening)
  P->>P: route(opening): routine?
  alt routine
    P-->>L: call evaluate_eligibility(stay)
    L->>E: evaluate_eligibility
    E-->>L: action, points, reasons, citations
    L->>P: complete(with tool result)
    P-->>L: submit_recommendation(template filled from the result)
  else not routine, or the engine tool failed
    P->>API: same messages (exact cache first)
    API-->>P: tool calls or submission
    P-->>L: the model's turn (+ privacy decline if asked about another member)
  end
  L->>L: Stage 9 validation
  L-->>W: validated draft, or the rules result as fallback
```

1. The worker hands the loop the engine's result and the member's messages.
2. Arm B decides the route from that opening message alone, deterministically.
3. On a template run, it asks the engine's own tool, then submits the template filled from that answer. No model, no
   tokens.
4. Otherwise the API answers, through the exact cache.
5. Either way, Stage 9's validation decides whether a draft is stored, and a person approves any credit.

## A GPU session (arm C)

```mermaid
flowchart LR
  UP["up: cap check, Secure Cloud only, no volumes"] --> WD[watchdog: delete at deadline]
  UP --> RDY["wait-ready: 401 without the key; stops on a crash loop"]
  RDY --> RUN[raw load, then the dev run]
  RUN --> RULE{dev rule met?}
  RULE -- no --> DOWN
  RULE -- yes --> SEAL[sealed runs if time allows] --> DOWN
  DOWN["down: delete, ledger row, proof 0 pods / 0 volumes"]
```

## The Serving Decision Explorer

A read-only Streamlit app (`explorer/`) beside the harness, not part of the serving path. It reads the stored results
and imports the cost model; it never runs an arm.

```mermaid
flowchart LR
  U[Visitor's choices] --> M[explorer/model.py]
  R[results/ summaries and the comparison file] --> F[explorer/figures.py]
  CM[scripts/serving_cost_model.py] --> F
  F --> M
  M --> P[explorer/streamlit_app.py: cited lines only]
```

Every value carries its source file. Details and checks: [explorer.md](explorer.md).

## Scaling path

- **The API share** is bounded by the provider's rate limits. The sweep reached 4 workers without a 429.
  **Roadmap:** more workers behind the gateway's bounded queue.
- **Templates** cost no tokens and finished in about a second. They scale with the rules engine, not the model.
- **Self-hosting** would need a queue that keeps a GPU busy around the clock to approach the API's cost (projection:
  about 450,000 cases a month on one L40S), and a model that passes the quality rule. Neither holds at this workload.
