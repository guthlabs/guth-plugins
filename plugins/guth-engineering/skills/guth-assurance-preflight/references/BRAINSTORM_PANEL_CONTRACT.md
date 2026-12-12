# Guth recorded brainstorm panel contract v0.1

Status: `FOUNDER-DIRECTED SKILL CANDIDATE / PROCEDURAL CONTROL / NOT PRODUCT CANON / NO EFFECT AUTHORITY`

## Trigger and boundary

Run this panel for every structured R2/R3 brainstorm and whenever the owner explicitly asks to brainstorm. Do not run it for ordinary conversation, a terse factual answer, or a provider call whose data, cost, or authority boundary is unresolved.

The panel creates critique evidence only. It does not create truth, consensus, independence, adoption, certification, authority, or permission to act.

## Fixed roles

- Sonnet builder: propose the strongest workable option.
- Sonnet adversary: identify hidden assumptions, contamination, security, and failure modes.
- Sonnet operator: test execution, recovery, cost, latency, and maintenance reality.
- GPT builder: independently construct a materially different option.
- GPT assurance critic: audit evidence, contradictions, reversibility, and effect boundaries.
- Assigned-agent conductor: freeze the question, verify sources, compare outputs, preserve dissent, and make the final recommendation.

Role separation is useful diversity, not proof of independence. Multiple passes by the same model family or provider must never be called independent assurance.

## Frozen input manifest

Before dispatch, freeze a bounded, non-sensitive manifest containing:

- task and assigned-agent IDs;
- exact question and role prompt;
- permitted source locators and hashes;
- tenant, namespace, and sensitivity;
- claims requiring current research;
- prohibited data and effects;
- provider/model route and cost ceiling;
- stop conditions.

Do not include credentials, unrelated transcripts, cross-tenant data, private third-party content, or hidden reasoning.

## Transcript custody

Do not launch a headless provider directly. Use a qualified wrapper that captures, for every pass:

- run, task, assigned-agent, and role IDs;
- provider account, exact model/version, CLI and wrapper versions;
- prompt and frozen-manifest hashes;
- observable prompt and observable output;
- stdout, stderr, exit status, provider/session IDs when exposed;
- start/end timestamps, latency, token usage, and cost;
- output hash, storage locator, tenant, namespace, sensitivity, and authority boundary.

Never request or claim hidden chain-of-thought. Ask for conclusions, concise rationale, assumptions, sources, tests, and uncertainties. A pass without a complete observable transcript receipt is `INCOMPLETE` and cannot support a freeze decision.

Codex subagents require the same external manifest and receipt even when their raw turns also exist in the current task system. Platform retention is not a substitute for a fleet-owned export.

## Qualification and spending

Before the first live provider call, qualify the wrapper with synthetic non-sensitive inputs and prove transcript recovery after an interrupted or failed run. Require either an adopted standing budget or explicit per-run approval. Provider credentials, model access, and account availability do not authorize spending.

When qualification, capture, privacy, or cost approval is absent, return `PANEL_HELD`, identify the exact missing control, and continue only with a labeled local provisional comparison.

## Conductor synthesis

The conductor must:

1. source-verify material factual claims;
2. cluster materially distinct options without flattening dissent;
3. compare safety, evidence, reversibility, cost, latency, maintenance, and user effect;
4. distinguish observation, inference, proposal, and unavailable evidence;
5. state which evidence would change the recommendation;
6. issue a decision record or hold boundary tied to the panel receipt set.

Do not use majority vote, verbosity, confidence language, or model prestige as the decision rule.
