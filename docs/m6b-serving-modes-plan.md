# M6b plan: serving modes for the same workload

> Simulated engagement, synthetic data. DRAFT experiment design, 2026-11-27. Nothing here has run. Provider facts
> marked *to verify* are read from official docs before the experiment, not assumed.

## The question

For the same requests (the sealed held-out split, first investigation per case), which way of **delivering** the
draft gives the agent the best experience at an acceptable cost? The draft step itself doesn't change: the same
loop, prompt, tools and validation (D-005). Only the delivery changes.

| Mode | What the agent sees | Fits when |
|---|---|---|
| **Sync** (today) | Waits on the page until the validated draft is stored | The agent stays on the case |
| **Streaming** | Progress, then an *unvalidated preview* of the reply as the model writes it, replaced by the validated draft | The wait feels long but the agent stays |
| **Async + webhook** | "Working on it"; the agent moves on; a notification when the validated draft is stored | Agents work several cases at once |
| **Nightly batch** | Drafts ready next morning for requests that arrived after hours | Nothing urgent; cost matters most |

## Arms in this experiment

Arm A (API) in all four modes. Arm C (self-hosted) in sync and streaming, in one GPU session shared with M6. Arm B's
template share is instant in every mode, so it's reported once and not repeated.

## Definitions (docs/metrics-audit.md section 6, unchanged, plus three)

- **VDR**: unchanged. Streaming and async don't change VDR; a gain in *feel* is never reported as a VDR gain.
- **Time to first visible progress (TFVP)**: request to the first thing on the agent's screen that's more than a
  spinner. Sync: = VDR. Streaming: the first preview character of `draft_reply`. Async: the "working on it" answer.
- **Preview rejection rate** (streaming): previews whose case then fails validation (the preview is withdrawn).
  Showing unvalidated text is a risk; it's labelled "draft in progress, not checked" and replaced, never approved.
- **Time to notify (TTN)** (async): request to webhook delivered and acknowledged, including retries.

## How each mode is built (no new AI)

- **Streaming:** the submit turn's tool-call arguments stream as JSON fragments (Anthropic `input_json_delta`, *to
  verify*; OpenAI-compatible `tool_calls[].function.arguments` deltas, already handled in
  `arms/c_selfhost/openai_compat.py`). A small incremental parser pulls the `draft_reply` string as it grows. Earlier
  turns stream progress events only ("checking the stay", from tool names).
- **Async:** the gateway answers `202` with a job ID; Stage 9's worker runs the job; on store, the gateway posts a
  signed webhook (HMAC-SHA256 over the body with a per-subscriber secret, timestamp, retry with backoff up to 5 times,
  idempotency key = job ID). The receiver is a local test server that records arrival times.
- **Nightly batch:** the tool loop needs about 3.7 model turns per case, one after another. Through a batch API each
  turn is a separate batch round trip (*to verify*: Anthropic Message Batches pricing, tool-use support, typical
  completion time). The design runs 20 cases turn by turn through batches and measures the wall time per round and
  the cost against sync. The expected finding to check: batching saves money only for work that can wait a day per
  turn, so it suits backlog re-drafting, not new requests. Reported as measured either way.

## What's measured

Per mode: VDR p50 / p95, TFVP p50 / p95, TTN p50 / p95 (async), preview rejection rate (streaming), cost per correct
draft, agent waiting time per case (sync: VDR; async: 0 waiting, plus a modelled context-switch cost *labelled
assumption*, not measured), webhook delivery failures and retries.

## Acceptance criteria (before any run)

- The same 80 sealed cases, first investigation, three runs per mode for arm A (one for batch).
- Quality and guardrails in every mode equal arm A sync's on the same run index (delivery can't change decisions);
  any difference is a bug, found and fixed before results count.
- Streaming previews never reach an approval screen (test), and every withdrawn preview is logged.
- Webhooks: 0 lost (every stored draft is notified or shows as failed after 5 retries); signatures verified.

## Stop conditions

- API spend for M6b passes its envelope ($1.50) → stop.
- Any mode changes a decision field → stop and fix before going on.
- Batch completion beyond 24 h per round → report and stop the batch arm (don't wait days).

## Estimate

About 8 hours of work. API ≈ $1.50 (three runs × 80 cases × 3 modes at ≈ $0.0018, plus 20 batch cases; batch
discount *to verify*). GPU ≈ $1.50 (about 2 hours of the M6 session).
