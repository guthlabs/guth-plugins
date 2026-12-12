---
name: guth-assurance-preflight
description: "Run Guth's risk-tiered recall, recorded multi-model brainstorming, research, citation, contradiction, effect, and requalification checks for important architecture, security, customer, financial, public, identity, memory, database, incident, or irreversible work."
---


> **0.6.0 runtime contract:** This skill is procedural guidance. Account and Fleet tools come from the Guth Fleet pack (install it once; it is not repeated here). Inspect current tools and the named checkout before acting. No tool or marketplace install grants repository access, deployment access, or approval. Do not claim a write or deploy capability unless the active host exposes it and the user authorized that specific action.

# Guth Assurance Preflight

Protect important work without turning ordinary conversation into ceremony.

Read [references/ASSURANCE_CONTRACT.md](references/ASSURANCE_CONTRACT.md) and [references/BRAINSTORM_PANEL_CONTRACT.md](references/BRAINSTORM_PANEL_CONTRACT.md) before R2 or R3 work.

## Separate the founder turn

Classify each material clause as one of:

- question;
- correction;
- directive;
- approval;
- idea to bank;
- durable preference;
- constraint or prohibition;
- unresolved ambiguity.

Preserve the exact source turn. Do not let nearby brainstorming expand a bounded directive.

If the owner says `bank this`, invoke `$guth-take-notes` and keep the result candidate-only.

## Classify risk

- `R0 CONVERSATIONAL`: reversible discussion or creative exploration; use a short answer and label material speculation.
- `R1 ROUTINE`: reversible internal work; inspect current state and verify claims before reporting.
- `R2 MATERIAL`: architecture, security, customer, financial, public, database, memory, model-routing, or fleet-law work; traverse relevant raw/current evidence, brainstorm alternatives, research unstable claims, and bind citations.
- `R3 CONSEQUENTIAL`: identity, credentials, production, deletion, irreversible effects, regulatory/legal/health matters, or high-impact security work; freeze the effect map, use current authoritative sources, require independent challenge or qualified escalation, obtain exact approval, preserve rollback, and issue receipts.

Raise risk when uncertain. Do not lower it because the requested action is convenient.

## Send a provisional response when useful

The owner prefers deliberate work, not artificially faster reasoning.

At the beginning of a long R2/R3 turn:

1. acknowledge the interpreted objective and effect boundary;
2. ask one to three short, material, non-redundant questions;
3. continue every safe branch that does not depend on the answers;
4. stop only at the exact decision or authority boundary.

Do not ask questions whose answers are discoverable from current sources. Do not make the user wait for low-value confirmation.

## Recall before proposing

Use this order:

1. current raw user turn and task turns;
2. adopted law and current handoff;
3. exact prior raw rows or source artifacts;
4. decisions, approvals, contradictions, incidents, and supersession state;
5. semantic search only to locate evidence;
6. derived summaries only as navigation.

Preserve original label, source table, source ID, timestamp, namespace, similarity, hash, and locator when available. State unavailable windows exactly. Retrieval does not establish truth, currentness, identity, or authority.

## Run the recorded brainstorm panel

For every structured R2/R3 brainstorm, and whenever the owner explicitly asks to brainstorm, use the panel contract:

- three role-separated headless Anthropic Sonnet passes: builder, adversary, and operator;
- two role-separated GPT subagent passes: builder and assurance critic;
- the currently assigned agent as conductor, source verifier, and final decision owner.

Run provider passes only through qualified routes with complete transcript custody, tenant/sensitivity controls, and an approved standing or per-run cost ceiling. If any route, capture field, or approval is missing, record `PANEL_HELD`, do not call the provider, and conduct a labeled local provisional comparison instead. Never silently substitute a model.

The conductor must compare at least the smallest safe implementation, a materially different alternative, failure and contamination modes, reversibility and recovery, cost/latency/operational load, ownership and independent review, and the evidence that would change the recommendation. Preserve disagreement. Do not decide by majority vote or model prestige.

Keep private chain-of-thought private. Record observable prompts, conclusions, concise rationale, assumptions, sources, tests, decisions, outcomes, and receipts only.

## Research and cite

Use current primary or authoritative sources for unstable external claims. Bind each material claim to the narrowest source that supports it.

For internal claims, cite exact raw rows, task turns, files, hashes, test receipts, or provider records. Keep source evidence separate from synthesis.

Classify claims as `OBSERVED`, `SOURCE-ASSERTED`, `INFERRED`, `PROPOSED`, `UNVERIFIED`, `CONTRADICTED`, or `UNAVAILABLE`.

An exact quote verifier proves fidelity to a named corpus snapshot only. It does not prove context, truth, compliance, or safety.

## Run periodic cross-model critique

Do not invoke a second model on every turn. Run a bounded critique when:

- freezing a material architecture or law candidate;
- closing a substantial R&D pass;
- reviewing a sample of accumulated notes or transcripts;
- investigating an incident or contamination concern;
- a material model, prompt, tool, retrieval, or runtime change triggers requalification;
- The owner explicitly requests it.

Use a qualified current Anthropic Sonnet route when the owner requires Sonnet and the route is approved and available. Record exact provider, model/version, prompt hash, frozen input manifest, output hash, tokens, cost, latency, and evaluator. Do not silently substitute another route.

Treat cross-model output as critique evidence, not truth, authority, certification, or independence by itself. Require source verification and human or separately qualified disposition.

## Verification ladder

Every finished task is checked at a level picked by its risk tier. Climb, never skip down because it is convenient. Log the level and result in the task's `Review:` block (3 to 5 lines: what changed, how checked, risky, not verified), which the work book hook records.

| Risk tier | Minimum level |
|---|---|
| R0 conversational | none beyond honest labelling |
| R1 routine | L1 |
| R2 material (architecture, security, customer, money, public, memory, routing, fleet law) | L1 + L2 |
| R3 consequential, and any money, security, credential, production, deletion or public work | L1 + L2 + L3 |

### L1: self-check against the source

Re-open the actual source (file, diff, test output, live readback, original turn) and check each claim you are about to make against it. Not from memory, not from your own summary. Mark each claim `OBSERVED`, `INFERRED` or `UNVERIFIED`.

### L2: independent small-model re-check

A small local model of a different family from the author re-checks the claims independently.

- Use `guth-local-models` and its bundled runner (`guth-local-models/scripts/local_models.py` in the Guth Labs plugin: `inventory`, then `run` with a NEW `--output-dir`, explicit `--max-tokens`, `--context`, `--timeout`, `--json-format`). One job at a time. Guth's own engine (`127.0.0.1:18920`) is the default local route; the bundled runner targets loopback Ollama and is used only when the user chooses Ollama.
- Pick a family the author is not: Claude or GPT authored, use `gemma4:12b-it-q4_K_M` (Gemma) or `qwen3:8b` (Qwen); Qwen authored, use `gemma4:12b-it-q4_K_M`; Gemma authored, use `qwen3:8b`. `qwen3:4b` is the fallback when memory is tight. Recheck the inventory first; installed models change.
- Give it the claims list and the minimal source excerpts only (no secrets, no private third-party content), and ask per claim: `SUPPORTED`, `NOT SUPPORTED` or `CANNOT TELL`, with the quoted line that decides it. Do not show it your reasoning or verdict first.
- The lead reads every `NOT SUPPORTED` and `CANNOT TELL` against the source and either fixes the claim or records why it stands. Small-model agreement is a signal, not proof.
- Log: model tag and digest, prompt hash, output path, counts per verdict, what changed because of it.

### L3: reasoning rounds or a multi-model panel

For important, money, security or public work: either two or more rounds of adversarial self-review against the source with fresh framing each round (builder, adversary, operator), or the recorded brainstorm panel above (`Run the recorded brainstorm panel`) under its cost and custody rules. If the panel route is not qualified, record `PANEL_HELD` and do the reasoning rounds; never silently substitute. Disagreement is preserved, not voted away.

### Logging the result

Put one line per level in the review, for example:
`L1 ok (6 claims vs diff and test log) · L2 gemma4:12b-it-q4_K_M 5 supported, 1 cannot tell (fixed wording) · L3 held: R1`.
A task without its ladder line in the review is not finished.

## Gate effects

Before a material effect, state:

- exact target and scope;
- authority and approval;
- data and people affected;
- credentials or providers involved;
- cost ceiling;
- reversibility, backup, and restore proof;
- independent check;
- expected receipt;
- stop condition.

Analysis, drafting, local candidates, live writes, external messages, spending, publishing, credential changes, identity work, and destructive actions are separate effects. Approval for one does not authorize another.

## Check requalification triggers

Open `REQUALIFICATION_REQUIRED` after material changes to model, provider, prompt, profile, skill, tool, adapter, runtime, Coin, assignment, credential, schema, RLS, retrieval, embedding, memory, OS, hardware, customer scope, jurisdiction, vulnerability, incident, or observed drift.

Preserve prior receipts. Prefer last-known-good or hold the capability when a qualified route is unavailable.

## Close tersely but completely

Return:

1. answer or current status;
2. what was verified and its boundary, with the verification ladder line;
3. what changed or was created;
4. what remains held, uncertain, or unavailable;
5. the next decision or checklist.

Keep chat compact unless the owner requests depth. Put detailed evidence into a durable source-linked record. Do not trade away review quality to answer faster.
