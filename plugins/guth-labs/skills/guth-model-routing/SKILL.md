---
name: guth-model-routing
description: "Route Guth work to suitable smaller-model specialists, control repeated attempts, and review delegated results."
---


> **0.6.0 runtime contract:** The `guth-labs` tool server is opt-in: it is not registered until the owner adds it with an approved loopback `GUTH_LABS_URL` and `GUTH_LABS_TOKEN_FILE` (see the pack README). Until then Labs tools are unavailable. When connected, `tools/list` from that service is authoritative. Never infer a route, model, dataset, price, provider, schedule, consent, or run state. A synthetic transport fixture is not a science run. Ask for explicit authorization before any non-preview create or budgeted action. Local models run on Guth's own engine (`127.0.0.1:18920`) by default; Ollama only when the user chooses it.

# Guth model routing

Use the [shared routing policy](references/MODEL_ROUTING_POLICY.md), revision 2026-09-17.1, and the acting runtime's saved specialist catalog. The owner's default is GPT-5.6 Sol High; preserve any explicitly selected lead model and effort. This guidance does not switch an active runtime.

Before separable production work, retain a compact dispatch decision. Assign useful bounded slices: Luna medium for narrow lookup, inventory, extraction or documentation work; Terra medium/high for implementation, debugging and bounded specialist review. Escalate difficult architecture, security or unresolved integration to Astra high/xhigh when warranted. The selected lead independently verifies all results. These choices are operating preferences, not measured quality or subscription-savings guarantees.

Give the worker an exact outcome, owned files or read-only boundary, minimal relevant source subset, saved specialist reference when available, and acceptance evidence. Specify its model and effort explicitly to avoid unintended inheritance. Start with one or two independently useful workers; increase only for genuinely independent work. Use native subagents within the current task; a worker is not a new persistent Guth agent.

Keep the lead doing useful independent work. Review every returned deliverable against original evidence, actual changes and appropriate checks before integration or completion. Preserve useful receipts and the specialist's qualification state. Reuse a suitable worker for related follow-up; avoid duplicate writers and repeated cheap failures.

Directly handle tiny or dependent work when delegation has no independently useful slice; record the concrete reason for meaningful tasks. Do not create ceremonial workers to meet a count.

API batch jobs are a separate execution route. Use them when the user authorizes provider work, with the actual provider/model, frozen source requests, a bounded cost estimate, durable job IDs, raw outputs and error/usage receipts. A chat subagent is not an API batch, and an authored skill is not an installed or qualified capability.

## Routing hub

This is the entry point for routing. Go on to the focused skill when its trigger fits:

- `guth-specialist-router`: pick the smallest qualified specialist team or compose a multi-specialist workflow.
- `guth-bounded-delivery`: plan and read back an implementation split into exclusively owned outputs.
- `guth-local-models`: run a bounded job on a model installed on this host.
- `guth-provider-audits`: qualify or use several providers to cross-check work.

## Choose the execution route

The owner requested cost-aware delegation across the fleet. Keep the selected lead and choose a route that fits the actual work:

- Ordinary ChatGPT Chat: public research, brainstorming, comparisons, news/field-guide drafts and writing through `guth-regular-chat-research`. Verify Chat/Quick-chat mode in the existing regular Chrome profile. Never silently choose Work, Codex or an API. Lead coordination/review still consumes its own allowance; don't claim unlimited Chat or measured savings.
- Installed local models: bounded extraction, classification, rewriting, code suggestions and experiments through `guth-local-models`. Inventory the active host, check memory/resource availability, serialize jobs on a shared runtime, retain model/digest and results, and personally check accuracy. Local models do not automatically receive tools or live accounts. Reuse a proven task route; record failures and escalate on evidence.
- Codex workers: repository/tool-dependent work, implementation and review requiring that runtime. Use the smallest suitable model under the existing routing policy, after considering Chat/local routes for separable slices.

Skills guide routing; they do not force every request into delegation. Do simple work directly. Keep records in the acting agent's own Notebook. The two routes supplement the original 43 fleet skills: **45 shared skills total**. Individual agent skills/specialists remain additional.
