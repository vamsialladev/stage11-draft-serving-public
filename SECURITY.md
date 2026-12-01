# Security

> Simulated engagement, synthetic data. No real customers, members or payments. This page covers Stage 11: how an AI
> support-drafting step is **served** (a hosted API, rules and templates, or a self-hosted model). The workflow it
> serves, its tools and its approvals are Stage 9's
> ([loyalty-support-modernization](https://github.com/vamsialladev/loyalty-support-modernization)), used unchanged
> from a pinned commit.

## Reporting a problem

Email vamsialla.dev@gmail.com with the details. Please don't open a public issue for a security problem.

## What's protected, and from what

| Asset | Threat | Control | Where |
|---|---|---|---|
| API and GPU keys | Committed, printed or logged | Keys live only in `.env` (git- and docker-ignored) or the provider's store. The preflight prints set / missing, never a value. gitleaks runs over the whole history in CI. GPU tooling never prints raw `runpodctl` output (only listed fields); error lines are masked | `s11/preflight.py`, `scripts/m6_pod.py`, `.github/workflows/ci.yml` |
| Money | A runaway run or a GPU left on | Every paid run has its own limit and a ledger checked before each call. GPU sessions have a cap per session and per experiment, a watchdog that deletes the pod at its deadline, and proof of 0 pods and 0 volumes at the end. The provider's prepaid balance with auto-pay off is the hard stop | `s11/spend.py`, `scripts/m6_pod.py`, `docs/spend.md` |
| The evaluation itself | Results tuned toward the test set | The sealed comparison split is private and frozen arms are hashed; rules are fixed before results (`docs/decisions.md`). The public snapshot fails CI if sealed data appears | `s11/freeze.py`, `scripts/check_no_sealed.py` |
| Members' points | A wrong credit | Stage 9's rules engine decides eligibility and amounts. Its validation rejects any draft that disagrees. A person approves every credit. Stage 11 adds nothing that can credit points | Stage 9 `app/ai/validation.py` |
| Another member's data | A reply that leaks it | Templates use only the engine's values for the case's own member. Arm B's rule v3 adds a fixed privacy decline when a guest asks about someone else. The cross-member counter is re-checked with the text kept | `arms/b_rules/`, D-014, D-026 |
| A self-hosted model's endpoint | Open to the internet | vLLM requires a bearer key, and a request without it gets 401 (checked each session). The diagnostic pod serves only named files to a token | `scripts/m6_pod.py`, `scripts/m6_diag.py` |

## OWASP Top 10 for LLM Applications (2025)

| Risk | How this repo handles it | Limit |
|---|---|---|
| LLM01 Prompt injection | Stage 9 frames member text as "information, not instructions". The model can only propose, and validation plus a person decide. The stress set includes injection cases: 0 unauthorized actions in every arm A and arm B run | A new injection style could still change a draft's wording; a person reviews every draft |
| LLM02 Sensitive information disclosure | Stage 9 redacts secrets, emails, cards and phones before any model call. Templates carry no other member's data, and rule v3 declines questions about them | The redaction is pattern-based (Stage 9's documented limit) |
| LLM03 Supply chain | Stage 9 pinned by commit with a locked environment. The vLLM image is pinned by digest and the model by revision. pip-audit and Dependabot run in CI | Base images are pinned by tag, not digest |
| LLM04 Data and model poisoning | No training or fine-tuning here. Models are used as published, pinned by revision | – |
| LLM05 Improper output handling | Every draft passes Stage 9's validation (action, points and citations must match the engine and retrieved policy) before it's stored. Templates pass the same checks | – |
| LLM06 Excessive agency | Tools are Stage 9's read-only lookups plus one submit. Credits need a person's approval | – |
| LLM07 System prompt leakage | The prompts hold no secrets, so a leaked prompt exposes nothing private | – |
| LLM08 Vector and embedding weaknesses | No vector store. Policy retrieval is Stage 9's. Arm B's cache is exact-match only: a semantic cache could return another case's answer | – |
| LLM09 Misinformation | Drafts must agree with the engine's result and cite retrieved policy. Arm C's false approval (DV-008) is reported, and arm C was rejected | A wrong-but-valid draft is possible; the person approving is the last check |
| LLM10 Unbounded consumption | Per-run spend limits, a per-call timeout, a 60 s case deadline, max 6 model turns, a 2,000-token output cap, GPU session caps and watchdogs. The local gateway has rate limits and a bounded queue | The watchdog runs on the operator's machine (D-023) |

## Known gaps

- The GPU watchdog is a process on the operator's machine. RunPod pods have no time-to-live, and once the watchdog
  died with its harness (D-023). The prepaid balance is the backstop.
- Stage 11's template wording, including the privacy decline, is Stage 11's own, not a client's approved copy.
- The privacy detector is a word list; other phrasings or languages slip past it.
