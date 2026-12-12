# Primary-source ledger

Retrieved 2026-09-11. Each row maps the concrete claim used in this private pack to a current OpenAI primary page.

| Claim used here | Primary source |
| --- | --- |
| The Agents API exposes the OpenAI-managed Codex harness; it manages sessions, orchestration, compaction, and recovery while applications choose tools and environment. Its current data-residency/ZDR limits and model/tool/container billing are stated here. | [Agents API overview](https://developers.openai.com/api/docs/guides/agents-api/overview) |
| Platform API-key prerequisites are `api.agents.read`, `api.agents.write`, and `api.responses.write`; raw HTTP requires `OpenAI-Beta: agents=v1`. | [Agents API quickstart](https://developers.openai.com/api/docs/guides/agents-api/quickstart) |
| Saved-agent reuse, per-session override replacement semantics, `none`/`openai_hosted`/`self_hosted` environment choices, and server-side vault custody are configured here. | [Configuring Agents](https://developers.openai.com/api/docs/guides/agents-api/configuration) |
| Multi-agent uses harness-provided orchestration, limits concurrent subagents, shares the environment filesystem, and has specific inherited-tool/function-tool constraints. | [Multi-agent](https://developers.openai.com/api/docs/guides/agents-api/multi-agent) |
| Webhooks are signed; handlers must retrieve current session state for omitted details, and an `idle` session is not proof of a successful turn. | [Session webhooks](https://developers.openai.com/api/docs/guides/agents-api/sessions/webhooks) |
| Session events, saved items, turns, `subagent_id`, and best-effort usage support inspection; accounting can be null or change and is not a final bill. | [Observability and usage](https://developers.openai.com/api/docs/guides/agents-api/observability) |

## Explicit boundaries

This ledger documents a public-beta API surface. It does not prove a Guth project has the required permissions, that a specified environment is connected, that an API key may be used, or that a proposed tool/MCP server is authorized.