# Guth model routing and worker lifecycle

Policy ID: `guth.model-routing.v1` · Revision: `2026-09-17.1`
Status: **Owner-directed operating preference; active for instructed runtimes.**

Source: the owner's direction in a Stan task, September 6, 2026: the lead stays on a strong model and delegates bounded work to sub-agents on smaller models, and those specialists persist with their own field guides and tools.

## September 17 current preference

Default to **GPT-5.6 Sol High** for the lead when the owner has not chosen otherwise. Preserve the explicitly selected lead model and effort. Use Luna medium for narrow work, Terra medium or high for bounded implementation and specialist review, and Astra high or xhigh only for difficult architecture, security, or unresolved integration escalations. The selected lead independently reviews every deliverable.

Source: the owner, September 17, 2026, in a Stan task, following the owner's request to align all agent profiles and the plugin. This supersedes September 12's Astra-default and Sol-exception guidance; historical receipts remain evidence of their actual runs.

## Lead and workers

Guth/Pointguard, Stan, Tim and other instructed agents default to **GPT-5.6 Sol High** for coordination when available. A user's explicit model and reasoning selection always takes precedence, including an explicitly selected Astra lead. A saved preference does not change a running model or application setting by itself. Do not claim a runtime changed until its configuration is read back.

The lead owns scope, work decomposition, source/context selection, integration, final review and the response to the owner. It should delegate appropriate implementation work as well as research/review. A token-saving strategy that leaves all routine code production on the lead is incomplete. Directly answer trivial questions and perform genuinely tiny fixes without manufacturing a team.

Choose the smallest model sufficient for a bounded deliverable, using observed quality and available tool access. Current Codex candidate mappings are:

| Work | Initial candidate | Reasoning |
|---|---|---|
| Exact lookup, inventory subset, straightforward metadata/clerical transformation, narrow docs/accessibility check | `gpt-5.6-luna` | low or medium |
| Bounded implementation with clear interfaces, fixtures and file ownership | `gpt-5.6-terra` | medium; high when warranted |
| Implementation, debugging and bounded specialist review | `gpt-5.6-terra` | medium or high |
| Default lead: decomposition, integration, judgment and final review | `gpt-5.6-sol` | high |
| Escalation: difficult architecture/security, unresolved failures or integration beyond the current lead's evidence | `gpt-6-astra` | high or xhigh when justified |

These are operating candidates based on the models exposed in the September 6 runtime, not benchmark results or a guarantee of price order. Verify availability and actual configuration at dispatch. Use an existing qualified specialist's stronger bound when needed. Escalate after a meaningful failed attempt or evidence that the smaller model cannot meet the task; do not spend repeated cheap attempts on the same unresolved failure. Evaluate total effort, quality and latency, not model name alone.

Provider adapters preserve this pattern using models they actually expose. The currently requested Claude workflow remains Fable 5.1 coordinating, Opus 5 implementing, Sonnet 5 researching/reviewing, with Haiku only for suitable bounded clerical work where configured. Do not try to launch Astra inside an Anthropic-only runtime, silently replace the owner's selected provider/model, or claim one provider's model ran on another. Record a requested-but-unavailable model clearly.

## Delegation practice

### Required dispatch decision

For each meaningful build, implementation, investigation, or review task, the selected lead must make and retain a compact dispatch decision before separable production work. Use the relevant saved specialist catalogue when available. If a separately ownable slice is authorized and the runtime has capacity, dispatch primarily to Luna or Terra according to the candidate map. Keep urgent dependent work on the lead; use Astra only for a concrete escalation. The lead must not keep all routine production merely because it can do the work itself.

A no-dispatch decision is allowed only when the task is genuinely trivial, cannot be safely separated, is blocked on a dependency or exclusive build/device resource, lacks a qualified/available worker surface, or has no independently useful slice. Record the concrete reason. “The lead already has context,” “it may be faster,” and generic source ownership are not sufficient reasons. Reassess when the blocker clears or the task grows.

Dispatch a bounded implementation slice when it is safe to do so, not only lookups or reviews. Give every worker one exact outcome and ownership boundary. Do not manufacture low-value workers, duplicate an active writer, use a top-level user task to simulate a worker, or delegate authority the lead does not have.

1. Split meaningful independent deliverables before dispatch. Name each worker's objective, exact owned files or read-only scope, acceptance evidence, relevant source subset and dependency on other work.
2. Give each worker only the context it needs. Prefer no inherited long conversation for a narrow job. Include current user constraints and source locators, not unrelated history.
3. Delegate bounded coding work to an appropriate smaller model when it can be separated safely. Shared integration files have one explicit owner; source ownership is not a blanket reason for the lead to write every file.
4. Dispatch independent workers before waiting. Normally start with one or two useful workers; add more only when independent work and the runtime's actual capacity justify it. There is no one-worker-at-a-time rule. Serial work is appropriate when dependencies, shared files or build/device resources require it.
5. Keep the lead doing useful independent work while workers run. Integrate, source-check and test returned changes; worker success claims are not acceptance by themselves.
6. Reuse an existing worker for related follow-up/review while its context remains useful and the platform supports it. A fresh worker is appropriate for an independent scope, an isolated review, exhausted context or a closed session. Do not repeatedly create/close workers as a ritual.

## Worker lifecycle and identity

- **Agent:** Guth, Stan, Tim or another intentionally persistent identity with continuing configuration, history and references.
- **Specialist:** a persistent, reusable profile and resource pack available to an Agent, with its own retained job definition, guides, tool references and relevant work history.
- **Worker/subagent:** a temporary execution instance for an assigned job; its model and effort are chosen at dispatch.

Use native subagent tools for delegated pieces of the current task. Do not create a new user-owned top-level task or canonical Agent merely to obtain a worker. A UI label such as “Created an agent” can mean native worker creation; an assigned nickname is not a new durable Guth identity. “Finished” means a run completed; it does not by itself prove deletion.

Use meaningful specialist and task names at dispatch and in progress reports, such as Apple Accessibility, SwiftUI Builder and Build Reviewer. Keep a platform-assigned nickname separate from the specialist's stable name. Never invent a nickname-override capability: use the naming fields actually exposed by the current host. Guth's own future UI should display specialist name, job and observed model rather than relying on a random worker nickname.

Collect the worker result and useful source/test receipts before closing or releasing it. Release completed execution capacity when appropriate; preserve outputs and task/source references. Do not delete a persistent Agent, its notebook or memory to clean up a worker. Do not interrupt another operator's active task to force dispatch or delivery.

## Persistent specialists, temporary executions

The same saved specialist should be usable across successive tasks and model choices. The execution process may finish; the specialist's profile, resources and useful history remain. Do not reconstruct an established specialist from a generic prompt and discard everything after each invocation.

Each saved specialist pack retains a stable existing reference and revision, owning Agent or shared scope, job boundary, skill references, versioned field-guide/corpus sections, tool/instrument references and required access, model/effort routing guidance, and pointers to relevant prior work/checkpoints. Keep short current guidance distinct from dated work history. Load the useful subset for a job; do not inject its entire corpus or all previous conversations.

On dispatch, bind the temporary worker ID to that saved specialist reference/revision and the exact source/context packet. On return, retain the output and source/test receipts under the owning Agent's records and update the specialist's useful current-reference pointers after review. This saves continuity even when the platform cannot resume the exact execution session. Never erase these records merely to free a worker slot.

Tools and field guides persist as references with versions and availability/access status. A saved tool name is not proof that the current session can call it, and attaching a guide is not an access grant. Candidate packs retain their current qualification status. This policy does not silently mint canonical identities for the staged specialist catalogue.

Existing Tim plugin specialist definitions and field-guide bindings should be reused. Their presence establishes saved resources; automatic cross-run work-memory updates and shared cloud retrieval must be implemented/read back before claiming they work. If no fitting saved specialist exists, a generic bounded worker may handle the one-off task; preserve useful results and record any proposed reusable profile explicitly rather than pretending it was an existing specialist.

## Persistence and honest readback

Read this policy from the runtime entrypoint whenever routing meaningful work. Retain the same policy ID and revision in runtime/plugin adapters, future Guth dispatch configuration and handoff records. Local instruction files guide current agents; product-runtime enforcement and shared backend configuration must be implemented and verified separately.

For each meaningful task retain a compact dispatch decision: parent task/Agent, policy revision, specialist catalogue checked, separable-slice assessment, and either the no-dispatch reason or the dispatched worker records. For a meaningful dispatch retain: temporary worker ID, specialist reference if applicable, requested model/effort, observed model/effort when available, concise routing reason, exact ownership, result/source paths and validation outcome. Mark unavailable actual-model or usage fields unknown; do not fabricate receipts or infer them from a display label. A short team summary is enough for the owner; internal routing metadata should not clutter the product UI.

This operating preference does not grant source, account, provider-budget or deployment authority. Existing task authorization still determines effects. Reading it creates no worker, schedule, watcher or background service.

Configuration reference verified on September 6: [OpenAI Docs — Subagents](https://learn.chatgpt.com/docs/agent-configuration/subagents). Custom agent files can specify name, developer instructions, model and reasoning effort; omitted controls inherit from the parent. Model and role defaults must still be checked against the current runtime. Local model choices in this policy follow the owner's explicit selection and currently exposed model metadata.
