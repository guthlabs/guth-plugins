---
name: guth-platform-specialists
description: "Route Guth platform work to focused specialists for Cloudflare Workers, OpenAI agents, local MCP, plugins, and Claude Code connectors."
---


> **0.6.0 runtime contract:** This skill is procedural guidance. Account and Fleet tools come from the Guth Fleet pack (install it once; it is not repeated here). Inspect current tools and the named checkout before acting. No tool or marketplace install grants repository access, deployment access, or approval. Do not claim a write or deploy capability unless the active host exposes it and the user authorized that specific action.

# Guth platform specialists

Use this router when a platform decision needs a focused source review. First identify the current runtime and exact repository, then select the smallest relevant guide below. A guide provides methods; it grants no credentials, access, identity, or approval.

| Work | Guide |
|---|---|
| Cloudflare Workers, routes, static assets, D1, and deployment | `guth-cloudflare-engineering-handbook` |
| OpenAI Agents API and SDK | `guth-openai-agents-api` |
| Guth plugin manifests and MCP servers | `openai-universal-plugins` |
| Claude Code connectors and plugin lifecycle | `guth-github-engineering` |
| Local MCP transport and tool contracts | `guth-fleet` or `guth-labs-propose`, depending on the service |

When the requested platform is missing from this package, state the gap and use the platform's current primary documentation. Do not guess endpoints, credentials, limits, deployment status, or account privileges. Before writes, confirm that the exact current source supports the requested action and that the user authorized it.
