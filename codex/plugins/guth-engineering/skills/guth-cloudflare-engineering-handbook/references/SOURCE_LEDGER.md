# Cloudflare primary-source ledger

Accessed 2026-09-11. These are official Cloudflare documentation pages. Reopen the relevant page at use; numerical limits, pricing, beta status, compatibility behavior, and CLI syntax are time-sensitive.

| Claim used by this handbook | Exact primary source | Limits and refresh trigger |
|---|---|---|
| Keep compatibility dates current, generate binding types, store secrets outside source, avoid global mutable request state, stream bodies, and use `waitUntil` deliberately. | [Workers Best Practices](https://developers.cloudflare.com/workers/best-practices/workers-best-practices/) | Broad runtime guidance; recheck on compatibility-date or Wrangler upgrade. |
| A Worker route pattern attaches logic to proxied zone traffic and route precedence matters. | [Workers Routes](https://developers.cloudflare.com/workers/configuration/routing/routes/) | Inventory the actual zone before mutation; documentation does not prove Guth route state. |
| Static assets deploy with Worker code and can be reached through an assets binding with configurable routing. | [Workers Static Assets](https://developers.cloudflare.com/workers/static-assets/) | Recheck asset limits and Wrangler schema for the current plan/version. |
| Durable Objects can own WebSockets; Hibernation reduces active duration while preserving connections. | [Use WebSockets in Durable Objects](https://developers.cloudflare.com/durable-objects/best-practices/websockets/) | Hibernation does not persist arbitrary in-memory state; test wake/reconstruction. |
| R2 object and listing operations are strongly consistent, while cached content can remain stale. | [R2 consistency model](https://developers.cloudflare.com/r2/reference/consistency/) | Does not supply tenant authorization or cache purge by itself. |
| Queue consumers receive batches with configurable size/timeout and retry/delay behavior. | [Queues batching, retries, and delays](https://developers.cloudflare.com/queues/configuration/batching-retries/) | Delivery is at least once; recheck plan limits and dead-letter rules. |
| Workflow steps may retry, should contain I/O, need stable names, and must make external effects idempotent. | [Rules of Workflows](https://developers.cloudflare.com/workflows/build/rules-of-workflows/) | Product behavior and limits may change; inspect running-version compatibility. |
| Remote MCP authorization uses OAuth and server-side authorization; Workers OAuth Provider supports several identity-provider patterns. | [MCP authorization](https://developers.cloudflare.com/agents/model-context-protocol/protocol/authorization/) | Provider patterns do not replace RFC resource/audience validation or object authorization. |
| Workers observability includes metrics, logs, traces, Tail Workers, Logpush, and OpenTelemetry export paths. | [Workers observability](https://developers.cloudflare.com/workers/observability/) | Availability, retention, sampling, and cost vary by product/plan. |
| Rollback redeploys an earlier version, does not change connected resources, is limited to recent published versions, and can be blocked by binding or Durable Object lifecycle changes. | [Workers rollbacks](https://developers.cloudflare.com/workers/versions-and-deployments/rollbacks/) | Page observed a 100-version window on 2026-09-11; recheck before release. |


