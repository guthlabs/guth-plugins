---
name: guth-openai-agents-api
description: "Plan and review OpenAI Platform Agents API integrations using the managed Codex harness, durable sessions, environments, subagents, tools, events, webhooks, observability, and cost controls."
---


> **0.6.0 runtime contract:** This skill is procedural guidance. Account and Fleet tools come from the Guth Fleet pack (install it once; it is not repeated here). Inspect current tools and the named checkout before acting. No tool or marketplace install grants repository access, deployment access, or approval. Do not claim a write or deploy capability unless the active host exposes it and the user authorized that specific action.

# OpenAI Platform Agents API

| Which OpenAI surface | Skill |
|---|---|
| Platform Agents API (managed Codex harness, sessions, environments) | `guth-openai-agents-api` (this one) |
| ChatGPT Workspace Agents (shared ChatGPT workflow, apps, publication) | `chatgpt-workspace-agents` |
| Build, test, package or publish OpenAI plugins for ChatGPT and Codex | `openai-universal-plugins` |

Use this skill for the current OpenAI Platform **Agents** surface. It is an API for an application to use the OpenAI-managed Codex harness; it is not a ChatGPT Workspace Agent configuration and it is not the deprecated visual Agent Builder.

1. Establish the application owner, project/API-key permissions, data-retention constraints, chosen model, tool/MCP boundary, and environment type before creating an agent or session.
2. Choose a saved agent only for reusable configuration. A session owns durable conversation and work. For one-off settings, supply `agent` at session creation; for a saved agent, use `agent_id` and record that supplied arrays/objects replace rather than merge the corresponding saved field.
3. Pick `none`, `openai_hosted`, or `self_hosted` intentionally. Keep application keys outside an environment. Treat self-hosted executor connection and environment keys as separate server-side operational controls.
4. Enable subagents only for independent work. Set a bounded `max_concurrent_subagents`, preserve shared-filesystem coordination rules, and inspect root plus subagent turns and usage.
5. Consume events by a bounded stream or signed webhook handler. Verify signatures, retrieve current session state before acting on a webhook, and distinguish idle from successful completion.
6. Estimate cost across root and subagent model calls, retries, applicable tools, sandbox compute, and third-party services. Usage is best effort and is not a final bill.

Do not create an environment, invoke the API, expose an API/environment/webhook secret, or claim Zero Data Retention eligibility from a self-hosted environment. The documented Agents API is US data-residency only and does not support ZDR.

## References

- [Field guide](references/field-guide.md): surface boundary, configuration, sessions, environments, delegation, event handling, and cost checklist.
- [Source ledger](references/sources.md): dated current primary-source claim map.