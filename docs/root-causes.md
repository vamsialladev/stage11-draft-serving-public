# M1: root causes and needs

> Simulated engagement, synthetic data. Written 2026-11-23, before any Stage 11 measurement. Observations come from
> Stage 9's stored live runs (held-out r1-r3: 240 case-runs, Claude Haiku 5.5, concurrency 1), profiled in
> `results/s9-profile-2026-11-23/`. Estimates are marked *estimate* and show their arithmetic. Roles are simulated.

## 1. Failure Pareto of the AI step

"Failure" means two different things here, so they're counted apart.

**a. Wrong case outcomes with the AI step (S9-C).** 6 of 240 case-runs: HO-xxx and HO-xxx, both scenario D11, in
all three runs. Expected "no adjustment", ended "unresolved". **Every Stage 9 arm fails D11 the same way**
(`benchmarks/reports/heldout/comparison.md`, D11 row), so it is not caused by the AI step, and a serving change
can't fix it. It stays in every arm's denominator.

**b. No validated draft (the loop ended early; S9-B's result stood).** 12 of 240 case-runs (5.0%):

| Cause | Case-runs | Cases | Was the case still right? | What it means for serving |
|---|---|---|---|---|
| `unresolvable_conflict` | 9 | HO-xxx, HO-xxx, HO-xxx (D25), every run | **Yes**: escalated, as labelled | By design: conflicting records go to a person. The model call was spent for nothing. Rules could route these before any call (arm B) |
| `invalid_result` | 3 | HO-xxx, HO-xxx (K04), HO-xxx (K03), once each | **Yes** (the second AI run or S9-B's result) | Non-deterministic: a different case each run. One repair wasn't enough. A weaker model (arm C) is likely to raise this; it must be counted, never hidden |

**c. What cutting turns does** (dev split, Stage 9's live ablations, `benchmarks/reports/live/dev-ablations.md`):
a 3-turn limit cut cost from $0.00180 to $0.00147 per case and p95 from 11.20 s to 9.17 s, but **fallbacks rose
from 2 to 36 of 100**. Case success held at 96/100 only because the rules result stands. Faster by cutting turns
means fewer drafts. That is why Stage 11 tracks **draft rate** next to latency.

## 2. Latency Pareto (where the 11.5 s p95 comes from)

| Driver | Evidence | Share of the problem |
|---|---|---|
| **Sequential turns** | 3.73 turns per case on average (p50 4, p95 6, max 8). Least squares over the 219 single-run cases: **1.67 s per turn** plus 2.3 s. p50 by turns: 2 turns 3.3 s, 3 turns 7.4 s, 4 turns 8.0 s, 5 turns 11.2 s | The main driver. *Estimate:* at 1.67 s a turn, a 6 s budget allows about (6 − 2.3) ÷ 1.67 ≈ **2.2 turns**. Today's median case uses 4 |
| **The long submit turn** | The last turn's output: p50 992, p95 1,404 tokens, against 113 to 115 tokens on turns 1 and 2. Turns 3 and 4 have output p50 821 and 926 | The second driver. This turn carries the proposal and the draft reply, and any thinking |
| **One case shape in the tail** | HO-xxx (D16, several stays) is the slowest case in all three runs: 25.0 s, 22.4 s, 15.4 s. It is the max and the p99 | A single case sets the tail. With 80 cases, the p95 is decided by about 4 values, so one case matters |
| Tools and the database | Not separable from stored data (per-step timings weren't kept). Tools are local reads against the mock API | Unknown; M2 measures it |
| Queueing | Never measured (concurrency 1) | Unknown; M2 measures it at the declared rate |

So three levers exist, and they belong to different arms:
- **Skip the model** for requests rules can settle (arm B). Removes all turns for those cases.
- **Make each turn faster**, mostly the long output turn (arm C, or a serving mode).
- **Show progress while waiting** (streaming, async notify). This changes how long the wait *feels*, not VDR. It's
  reported apart and never counted as a VDR gain.

Fewer turns through prompt or tool changes would be new AI work. That is outside this stage and would break the
like-for-like comparison.

## 3. Cost Pareto

| Driver | Evidence |
|---|---|
| Input tokens | **56.4%** of spend. Each turn resends the system prompt, tool schemas and history: turn 1 input p50 2,139 tokens, turn 4 p50 2,937 |
| Output tokens | **43.6%** of spend, mostly the submit turn |
| Turns 3 and 4 | **56.5%** of spend together (34.1% + 22.4%) |
| Cases with many turns | K04 (6.6 turns) and D10 (6.8 turns) cost about $0.0029 per case, nearly 2× the median ($0.0016) |
| Calls that ended without a draft | $0.015 of $0.408 held-out spend (**3.7%**) |
| Repeated prompt prefix | Stage 9 never priced or used prompt caching (ENT-17 not run). It's a real lever, but the shared caching platform is Stage 12, so it's recorded here and not built |

*Estimate*, at the declared volume: 320 cases a month × $0.0017 ≈ **$0.54 a month** for arm A. At the 100-property
scenario (16,000 a month): about **$27 a month**. At either volume, the cost Pareto matters far less than latency
and the fixed cost of any self-hosted capacity (`docs/plan.md`, M6 cost table).

## 4. Root causes, stated plainly

1. **The draft is slow because the loop is sequential**, not because one call is slow. Arm A can't reach 6 s at
   p95 with today's turn count unless each turn gets much faster.
2. **The submit turn is the expensive and slow one.** It writes about 1,000 tokens: proposal, explanation, draft
   reply and any thinking.
3. **Some model calls can't produce a draft by design** (D25 conflicts). Routing them before the model saves the
   call without changing any outcome.
4. **Quality is not the bottleneck at concurrency 1.** S9-C's case failures are shared by every arm. The risk in
   Stage 11 is that serving changes (a smaller model, cut turns, overload) *lower* quality or the draft rate. Hence
   guardrails, not quality targets.
5. **Nothing is known about behaviour under load.** That's the largest gap, and it's the one a serving decision
   depends on.

## 5. Needs by role (simulated, labelled)

| Role (simulated) | Need | How Stage 11 shows it | Metric |
|---|---|---|---|
| Support agent | A usable draft before switching tasks; a clear message when there isn't one | VDR at the declared rate; draft rate; fallback message | VDR p95, draft rate |
| Support operations lead | Drafts at peak, not only on a quiet day; a fallback that keeps cases moving | Base, 10× burst and 100-property runs; degraded-mode drill | VDR p95 at each rate, overload responses |
| Supervisor (approver) | No more wrong credits proposed than today | Guardrail on false approvals; approval binding untouched | False approvals per run |
| Finance partner | A cost per correct draft, a monthly ceiling, and where self-hosting would pay | Cost per correct draft per arm; crossover volume | $ per correct draft, crossover cases per month |
| Platform owner | Capacity, overload behaviour, a canary and rollback that work, a teardown that leaves nothing | GuideLLM and `vllm bench serve` sweeps, canary drill, teardown check | Goodput, 429/503 counts, rollback time, resources left after teardown |
| Security and privacy | No other member's data in any draft; PII rules unchanged; secrets never in files | Cross-member canaries (S03-style) on every arm; redaction reused unchanged | Cross-member leaks = 0 |
| FDE (engagement lead) | A decision a client leader can act on in 5 minutes, with what would reverse it | Decision memo (M9) | n/a |
