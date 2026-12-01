# Brief: how should we serve support drafts?

> **Simulated engagement.** A fictional hotel group (Beach Resort, Mountain Lodge), synthetic data. The three people
> below are **simulated personas**, written to shape the questions. They are not real people, and nothing they "say" is
> a measurement. Numbers marked *observed* come from Stage 9's stored results; *estimates* are labelled as such.

## The situation

The loyalty support team handles missing-points requests. Stage 9 showed that an AI step on top of the rules engine
gets more cases right on synthetic cases (case success 78/80 vs 71/80 for rules alone, held-out, 3 live runs). The AI
step investigates the case and writes a recommendation and a **draft reply** that a person reviews. Credits still need
a person's approval.

The AI step runs today on a hosted model API. Before a pilot, the group wants to know if that is the right way to serve
it, and how to release changes to it safely.

## What each person needs (simulated)

| Persona (simulated) | What they say | What they need from this work |
|---|---|---|
| **Support operations lead** | "My agents won't wait long on a page. If the draft is slow, they'll stop using it." | A draft ready fast enough to keep the agent on the case, at peak; drafts that are right; a clear fallback when the AI is down |
| **Finance partner** | "I need a number per case, and to know what happens to it if volume grows or prices change." | Cost per correct draft for each option, a monthly ceiling, and the volume where self-hosting would start to pay |
| **Platform owner** | "If we run a GPU, my team carries the pager. Show me it's worth it." | Capacity and overload behaviour, a canary and rollback that work, a runbook and owners, and a teardown that leaves nothing running |

## The decision

Which option should serve drafts for the pilot?

- **A. Hosted API, as it is today.**
- **B. Rules and approved templates, with caching, for routine requests; the API for the rest.** No new AI.
- **C. A self-hosted open-weight model,** in a default setup and a tuned one.

Later in the work, the same workload is compared across serving modes: on the page (sync), streamed, queued with a
callback, and nightly batch.

**Any of the three may win.** Option A or B winning is an acceptable result.

## What we already know (observed in Stage 9, synthetic)

- Option A costs about **$0.0017 per case** at list price, with p95 **11.6 s** to the end of the AI step, measured one
  case at a time.
- The AI step makes about **3.7 model calls per case**, one after another. Most of the time is the number of calls,
  not just the speed of each.
- Declared volume (an assumption from discovery, not a measurement): **about 320 requests a month**, about 45 a day at
  peak. At that volume, option A's model cost is about **$0.54 a month** (*estimate*: 320 × $0.0017).

## What success looks like (provisional, to be agreed)

- A validated draft ready within **6 s at p95** at a declared request rate and token sizes (*provisional target*;
  option A does not meet it today).
- No loss of quality, no more false approvals, and no cross-member data in any draft, compared with option A.
- A cost ceiling per correct draft, and a monthly ceiling.
- A safe release path: shadow run, comparison, canary, rollback drill.

## Out of scope

Fine-tuning (Stage 15). The shared gateway and caching platform (Stage 12); caching appears here only inside option B.
Real customer data, real users, and any claim of real savings.

## Constraints

Budget for the whole stage: GPU $40, API $10, **hard stop $60**. Every paid step is approved first, with its cost
estimate and teardown command. Secrets stay in environment variables or a secret manager.

## Discovery questions an FDE would ask

1. **Volume and shape.** What is the real monthly volume, and how does it arrive by hour and by season? What volume
   should we plan for in 12 and 36 months (more properties, more brands, more request types)?
2. **Waiting.** Does the agent sit on the case while the draft is made, or would they take "we'll notify you when it's
   ready"? How long before they switch to another task?
3. **What a good draft is.** Who decides that a draft can go out as written? Is there a style guide or approved
   wording we must follow?
4. **Where data may go.** Can case text go to a hosted model under the current contract (retention, region, sub-
   processors)? Is there any rule, now or coming, that would require self-hosting?
5. **How money is counted.** Is pay-per-call spending acceptable, or does finance prefer fixed capacity? Who owns a GPU
   bill, and what monthly ceiling would trigger a review?
6. **Who runs it.** Does the platform team already run GPU or container services with an on-call rota? What would a
   new GPU service cost them in people's time?
7. **When the AI is down.** Today the rules result stands. How long can that degraded mode last before it hurts the
   service level?
8. **Changing the model.** Who approves a model or prompt change, and how much shadow evidence do they want before a
   canary?
9. **Vendor risk.** How quickly would we need to switch if the hosted model's price, terms or availability changed?
   Is a second provider required?
10. **Routine requests.** Which request types are routine enough for an approved template today, and who owns those
    templates?
