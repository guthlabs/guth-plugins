# Field guide: OpenAI Platform Agents API

## Surface boundary

| Surface | What it is | Use this pack? |
| --- | --- | --- |
| **Platform Agents API** | Application API for the OpenAI-managed Codex harness, with durable sessions, optional environments, tools/MCP, artifacts, steering, and subagents. | Yes. |
| **ChatGPT Workspace Agents** | Shared ChatGPT workspace agents with a separate configuration and trigger model. | No. Use `chatgpt-workspace-agents`. |
| **Platform Agent Builder** | Visual workflow canvas with a separate migration/deprecation path. | No, except to plan an explicit migration. |
| **Plugin** | A distributable ChatGPT/Codex package for skills and optional MCP/UI. | No. Use `openai-universal-plugins`. |

The Guth Platform UI's **Agents** section corresponds to this API surface. API-key/project permissions and the target account's actual access still need verification before implementation.

## Design contract

- **Agent:** model, instructions, tools, MCP servers, reasoning/output controls, and optional multi-agent setting.
- **Session:** durable work and conversation state. Reuse the saved agent configuration only when that configuration is intentionally shared across sessions.
- **Environment:** `none`, `openai_hosted`, or `self_hosted`. An OpenAI-hosted environment is managed by OpenAI. A self-hosted one requires the application to connect an executor; it does not change the API's ZDR limitation.
- **Credentials:** application API key, environment key, vault credentials, and webhook signing secret belong in server-side custody, outside the agent environment and artifacts.

Use a session-level override carefully: supplied arrays and objects replace the saved agent's corresponding values; they do not merge. Record the final effective tools, MCP servers, and instructions for every security-sensitive run.

## Sessions, environments, and delegation

1. Start with `environment: none` for reasoning/tool-only work. Add an environment only for files or commands.
2. The quickstart requires `api.agents.read`, `api.agents.write`, and `api.responses.write`; the Beta header is required for raw HTTP clients and added by current SDKs.
3. For self-hosted execution, receive the environment connection event, retrieve current session state, and connect the executor using the environment ID and remote URL. Keep the application key outside that executor.
4. Enable `multi_agent` for independent tasks only. The coordinator and subagents share the environment filesystem. They inherit configured MCP tools, credentials, allowed tools, and web-search settings; subagents do not support function tools.
5. Bound `max_concurrent_subagents` and avoid parallel edits to the same files. The default documented limit is six subagents excluding the coordinator.

## Events, webhooks, and outcome handling

- Choose a streaming client when it can maintain the event connection; it remains open across idle events.
- Use webhooks when an application must react without a persistent stream. Verify the signature before parsing, then retrieve the session because webhook payloads omit details such as function arguments and required environment connection data.
- `agent.session.idle` means the session accepts more input. It does not prove the last turn succeeded. Check turn outcomes and tool results; a completed turn can contain failed tool calls.
- A self-hosted connection wait can last up to five minutes. Treat crash/disconnect and timeout as retry/recovery cases, not proof that queued input is durable.

## Observability, evaluation, and cost

Inspect saved session items, turns, command provenance, and `subagent_id` to understand delegated work. Recorded usage can be null or later change, so missing usage is not zero and it is not a final bill. Sum root-agent and subagent input/output/reasoning tokens, retries, tool/sandbox compute, and third-party charges for a cost estimate.

Use trace/session evidence to build representative evaluation cases, including tool failure, cancellation, environment failure, unintended shared-file edits, and subagent coordination. The cited docs establish observability and usage, not an automatic approval or a production evaluation result.

## Current documented limits

- The API manages context compaction and recovery, but data residency is currently US-only and ZDR is unsupported, including for self-hosted environments.
- API model, built-in-tool, and OpenAI-hosted-container charges follow their current pricing pages. Prices and access can change; check them when budgeting.
- Session deletion has no corresponding webhook and does not stop provider compute.