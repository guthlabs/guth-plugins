---
name: guth-evidence-led-design
description: "Shape Guth, Labs, and Business product/UI or engineering decisions with proportionate evidence from the current build, real usage data, and versioned sources."
metadata:
  short-description: Evidence-led Guth design decisions
---


> **0.6.0 runtime contract:** This skill is procedural guidance. Account and Fleet tools come from the Guth Fleet pack (install it once; it is not repeated here). Inspect current tools and the named checkout before acting. No tool or marketplace install grants repository access, deployment access, or approval. Do not claim a write or deploy capability unless the active host exposes it and the user authorized that specific action.

# Guth evidence-led design

Create a smooth, simple, coherent experience while keeping the evidence behind product and engineering choices visible. This skill is portable: resolve the current repository, product surface, data source, and authorization from the task. Do not assume a Stan path, credentials, analytics account, or brand-token file exists.

Use it for a material product/UI decision, a cross-surface design change, an engineering choice with user-experience impact, or a factual recommendation that may influence product work. Do not turn a wording fix, a small local edit using established components, or an actual observed output into mandatory web research.

## Start with the real surface

Before proposing a material change, inspect the smallest relevant current evidence:

- the implemented component, route, API boundary, tests, and existing design tokens;
- the UI in relevant loading, empty, error, signed-out, signed-in, and permission-denied states when those states affect the decision;
- real analytics, support evidence, experiment results, or task-success data when available and relevant;
- current primary documentation when a framework, browser, accessibility rule, platform behavior, performance technique, or external product fact informs the choice.

Preserve existing user preferences and established visual tokens. Guth, Labs, and Business should feel like one family through shared foundations, while product-specific context may change tone, density, and task flow. Treat brand sources as versioned inputs. Use the current approved token or brand source when the task identifies one. Otherwise preserve observed local tokens and label new values as proposed; do not infer that a named contributor or pending handoff remains current.

If analytics or a current surface is unavailable, say `UNKNOWN` and design a reversible, observable next step. Do not fabricate usage, testimonials, conversion, performance, accessibility, or customer claims. Synthetic fixtures are useful for layout and state coverage only when clearly labeled; they are never production truth.

Evidence guides a decision; it does not grant authority or add a new confirmation step to already-authorized work. A direct user preference is sufficient support for that preference. For a routine reversible fix, inspect and verify the affected local behavior without a research sweep. Research only the external or uncertain fact that could change a material choice.

## Make an evidence-shaped decision

Scale the work to the consequence and uncertainty. Reuse recent, versioned evidence when it still matches the affected surface. Update only the evidence likely to change the decision. For a material recommendation, distinguish:

| Claim kind | What supports it |
| --- | --- |
| Observed | Current repo/UI, test, analytics, or captured task result with locator and revision. |
| Standard or official behavior | Narrow current versioned primary documentation or standard. |
| Empirical finding | The study, dataset, population, date, and applicable limitation. |
| Inference or proposal | The supporting observations and the assumption that bridges them. |
| Unknown | The missing source or measurement; do not replace it with plausible detail. |

Prefer a small evidence map near the decision: source locator/version, claim kind, what it changes, and the limitation. Keep product-facing copy free of implementation jargon unless it helps the user decide or recover.

Evaluate the user journey, not only the happy-path screen. Consider task success, comprehension, accessibility, visual hierarchy, state transitions, perceived and measured performance, responsive behavior, authentication/authorization routing, errors, recovery, and destructive or high-cost actions. Preserve current access boundaries; a polished route must not expose a signed-out, wrong-tenant, stale-session, or unauthorized path.

## Work across product, UI, and engineering

For UI/design work, ground proposals in the current component tree and state behavior before changing navigation, forms, content hierarchy, feedback, or visual foundations. For product recommendations, separate what users did from what a team infers they need. For engineering choices, connect the option to the specific user-visible behavior, latency, failure mode, and operational constraint it changes.

Use standards and research as inputs, not decoration. Accessibility standards support requirements; empirical studies support bounded generalizations; neither proves a local task succeeds. Validate against the implemented route and representative states when the change warrants it.

When current agent and model-routing instructions permit it and a separable bounded review or extraction would materially help, delegate that slice to an appropriate worker. Give it the exact scope and source boundary. The lead verifies citations and integrates the result; a delegated summary is not user data, a live observation, or authority to act. This skill alone does not authorize unrelated provider batches, installers, scans, or background work.

## Report and hand off

Put the evidence note in the task's existing response, issue, implementation record, or review artifact when practical. Create a separate record only when the request, repository policy, durable handoff, or audit need calls for one. State the decision or draft, observed evidence, versioned external sources, assumptions, unknowns, impacted states, and relevant validation. State whether performance/accessibility/analytics observations are real, synthetic, or unavailable.

Reserve "proven for Guth," "users prefer," "fast," "accessible," and similar outcome language for evidence at the stated population, implementation, states, and time period. Otherwise describe the proposal or the specific checked criteria.

Use [behavior scenarios](references/behavior-scenarios.md) as practical review prompts when they fit the task. They illustrate judgment; they are not a literal checklist or approval gate.

Use `$guth-assurance-preflight` only when the request explicitly invokes it or the task meets that skill's current risk and consequence triggers. Ordinary reversible product and design work uses the proportional evidence flow here.
