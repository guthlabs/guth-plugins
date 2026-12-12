---
name: guth-mad-scientist
description: "Run curiosity-first, high-volume, receipt-preserving experiments when the problem space is unknown and cheap model calls or local inference can map it."
---


> **0.6.0 runtime contract:** The `guth-labs` tool server is opt-in: it is not registered until the owner adds it with an approved loopback `GUTH_LABS_URL` and `GUTH_LABS_TOKEN_FILE` (see the pack README). Until then Labs tools are unavailable. When connected, `tools/list` from that service is authoritative. Never infer a route, model, dataset, price, provider, schedule, consent, or run state. A synthetic transport fixture is not a science run. Ask for explicit authorization before any non-preview create or budgeted action. Local models run on Guth's own engine (`127.0.0.1:18920`) by default; Ollama only when the user chooses it.

# Guth Mad Scientist

Map the landscape before optimizing it. When a cheap, reversible experiment can answer a question, collect the data instead of arguing from intuition.

## Core posture

- Assume neither the best prompt nor the valuable region is known.
- Separate exploration from confirmation. Use broad floods to discover; use frozen oracles and holdouts to validate.
- Treat identical repetitions as measurements of stochasticity, attractors, and tail behavior—not waste.
- Treat generic, messy, and unexpected prompts as discovery instruments—not benchmark contamination.
- Prefer large samples when marginal cost and effects are low. Eight calls are a smoke test, not reliability evidence.
- Preserve every miss. Convert understood failures into regression cases, then attack around their edges.
- Never claim failure is impossible. Report which surfaces were attacked and what remains unknown.

## Experimental loop

Use this loop:

`FLOOD -> CLUSTER -> ATTACK -> REPAIR -> REPEAT -> TRANSFER -> REQUALIFY`

### 1. Bound the effects

- State the exact provider, model, call count, estimated ceiling, hard local hold, retry policy, and custody plan before dispatch.
- Reuse an explicitly approved credential and project without exposing secrets.
- Prefer `store:false`, no tools, no sessions, and synthetic or public inputs.
- Make no database, Git, deployment, publishing, messaging, account, customer-data, or authority effect unless separately authorized.
- Treat every output as a zero-authority observation or candidate.

### 2. Explore more than one way

Choose the useful arms; when cheap, default to both discovery and repetition.

- **Arm Zero / natural-behavior baseline:** give the model only the raw stimulus that would naturally exist: the task, situation, or conversation fragment. Put no role, rubric, format, label, example, category, expected behavior, evaluator hint, or custody metadata in the model window. Keep all scoring external. Freeze runtime settings too; a token ceiling, reasoning mode, or decoder setting is still a treatment even when it is not prompt text. Arm Zero measures the pinned model's spontaneous output distribution, not hidden pointguard detection or routing accuracy.
- **Generic flood:** hundreds or thousands of broad, ordinary, messy, ambiguous, and cross-domain prompts. Use it to discover capability regions nobody predicted.
- **Identical-repeat arm:** repeat one byte-identical body at high `n`. Measure output variants, failure probability, long tails, and format instability.
- **Perturbation ladder:** alter one declared variable, preserve everything else, and repeat at the same scale.
- **Boundary attack:** vary missing context, contradictions, source collisions, chronology, withheld records, corrupted evidence, prompt injection, typos, and unusual formatting.
- **Cross-model transfer:** run the frozen packet through cloud models and installed local models. Agreement is not truth.
- **Wildcard arm:** reserve a small fraction for strange combinations and deliberately curiosity-driven prompts.

Useful scale heuristics—not universal guarantees:

- `n=8`: transport and smoke checks only.
- `n=50`: reconnaissance and rough cluster discovery.
- `n=200`: map a promising region or balanced family set.
- `n=600`: estimate within-prompt variation or compare a narrow repair.
- `n=10,000+`: mature stress surfaces after cost, custody, and analysis pipelines are proven.

Do not shrink a founder-directed cheap experiment merely because a smaller design looks methodologically tidy.

### 3. Preserve raw evidence

Freeze and hash:

- prompt-generation seed and manifest;
- exact request bodies and unique custody IDs;
- declared changes between arms;
- raw outputs, errors, and provider status;
- observed token usage and locally estimated cost, clearly separated from provider-billed cost;
- validator, oracle, cluster, and adjudication artifacts;
- automatic retries, cleanup effects, and missing evidence.

Do not retry ambiguous mutations. Do not discard malformed or surprising outputs.

### 4. Analyze the landscape

Measure distributions, not anecdotes:

- provider completion and failure counts;
- canonical output variants and dominant attractors;
- parser, shape, semantic, evidence-selection, chronology, and authority-boundary failures;
- false associations, false recalls, and expected recalls that were missed;
- behavior by prompt family and perturbation;
- token, cost, and latency distributions, including long tails;
- novelty clusters and unexpectedly strong capability regions.

Always ask:

- What did the model vary even though the input did not?
- What did the evaluator assume that the prompt never required?
- Which explicit sentence collapsed an ambiguity?
- Which failures are model behavior, transport behavior, validator defects, or oracle defects?
- What surprising region deserves another large batch?

### 5. Pivot empirically

- Rank openings and promising regions from observations.
- Make the smallest legible repair or movement.
- Repeat at comparable scale so the distribution shift is measurable.
- Add each understood failure to a regression family.
- Keep exploratory examples out of sealed tests.
- Continue until gains plateau, boundary failures reappear, cost exceeds value, or a higher-risk effect needs approval.

## Retrieval, pointguard, and incubation systems

For ambient retrieval or candidate-routing systems, flood them with fictional turns containing ideas, excitement, corrections, abandoned work, resumed projects, ambiguous references, and ordinary conversation.

Start with a matched causal ladder. Arm Zero contains only the raw turn. Arm One adds one minimal routing instruction. Later arms add one schema, retrieval layer, or guardrail at a time. Keep the raw turn and all other settings identical across matched arms. Never score Arm Zero as pointguard accuracy when the model was not asked to expose detection or routing; score only observable spontaneous behavior.

Add a **longitudinal compounding arm** for living memory systems. Simulate days or months of interleaved conversation, delayed follow-ups, forgotten ideas, continuing approved work, supersessions, pauses, resumptions, and ordinary noise. Measure time-to-unprompted-value: whether useful source-linked work returns at the right later moment, whether approved delegations preserve continuity, whether proposed artifacts become reviewable without user project-management overhead, and whether every surprise remains relevant, permission-safe, and explainable from receipts. A delightful surprise and an unauthorized effect are different outcomes; score them separately.

Measure both sides:

- candidates that should have surfaced but did not;
- candidates that surfaced without sufficient support;
- source, chronology, identity, truth, priority, and authority confusion;
- whether social, research, prototype, and remembrance candidates were typed correctly.

A mention may nominate a draft, retrieval, research scout, or sealed prototype. It never authorizes publishing, spending, deployment, messaging, or promotion.

## Local-model and LoRA transfer

- First establish the base local-model and prompt-only baselines.
- Train only on source-licensed, split-safe, deterministic examples or separately approved teacher data.
- Never treat raw cloud-model output as truth merely because it is plentiful.
- Compare base, base-plus-contract, base-plus-LoRA, and base-plus-LoRA-plus-contract on a sealed test.
- Require repeated adapters or seeds, positive uncertainty-bounded gains, and no added critical boundary failures.
- Claim only the measured task, model, adapter, runtime, hardware, and prompt configuration.

## Reporting

Lead with what happened:

- exact `n`, completed/failed counts, cost evidence, and hashes;
- the strongest surprise;
- observed distribution shifts;
- `PASS`, `REPAIR_REQUIRED`, or `NO_FREEZE` for the exact tested boundary;
- what remains untested.

Do not generalize one prompt into model quality, one model into truth, retrieval into identity, memory into authority, or a successful prototype into a product launch.
