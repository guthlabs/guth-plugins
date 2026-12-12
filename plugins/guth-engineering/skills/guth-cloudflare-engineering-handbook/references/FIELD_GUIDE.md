# Cloudflare field guide for Guth services

Reviewed against official Cloudflare documentation on 2026-09-11. Use the source ledger to refresh any behavior, limit, beta status, or command that affects the current task.

## Navigate this guide

- [Workers and request paths](#workers-and-request-paths)
- [Routes and static assets](#routes-and-static-assets)
- [Durable Objects and realtime](#durable-objects-and-realtime)
- [R2](#r2)
- [Queues](#queues)
- [Workflows](#workflows)
- [MCP and OAuth](#mcp-and-oauth)
- [Security gate](#security-gate)
- [Observability](#observability)
- [Secrets and configuration](#secrets-and-configuration)
- [Deploy and rollback](#deploy-and-rollback)

## Workers and request paths

Keep one module Worker entry point and explicit route dispatch. Parse URL and method once, reject unknown paths before upstream calls, and keep handlers typed. Pin a compatibility date deliberately and regenerate binding types after every config change.

For every handler:

1. Validate method, path, content type, bounded body size, and schema.
2. Authenticate before any private lookup; derive user, tenant, resource, and grants from verified server state.
3. Apply authorization at the object or operation boundary.
4. Call a fixed binding or allowlisted origin. Avoid arbitrary proxy URLs.
5. Return bounded errors with request IDs and no secret, bearer, stack, or private record data.

Stream large responses. Avoid buffering unbounded objects. Use `ctx.waitUntil()` only for non-critical work whose failure is observable and whose continuation is authorized. Do not rely on global mutable state for a user's selection or session.

## Routes and static assets

Use custom domains when the Worker owns the hostname. Use routes when Worker logic must run in front of an existing proxied hostname. Review precedence and route patterns before attaching a Worker to an active zone.

Static assets deploy as part of the Worker version. Configure `assets.directory`, an optional `ASSETS` binding, and `run_worker_first` only for exact dynamic paths. Keep authentication endpoints and MCP paths Worker-first. Serve reviewed assets from fixed names; never let input choose an arbitrary asset or origin.

Route acceptance matrix:

| Check | Evidence |
|---|---|
| Exact hostname and paths | Wrangler config plus live response |
| Existing zone overlap | current routes/custom-domain inventory |
| Dynamic path precedence | positive and unknown-path tests |
| Asset fallback | missing asset and SPA/404 behavior |
| Security headers | CSP, nosniff, frame policy, referrer policy as applicable |
| Cache behavior | private/no-store and public cache rules separately |

## Durable Objects and realtime

Choose a Durable Object when one logical key needs serialized coordination, durable alarms, WebSocket ownership, or colocated state. Name the object from a server-validated tenant or resource key, never directly from untrusted arbitrary input.

Use the WebSocket Hibernation API for long-lived connections that do not need an active isolate continuously. Persist authoritative state before acknowledging changes. Reconstruct transient connection state after wake and treat disconnects as normal. Authentication at upgrade time does not excuse authorization checks on later messages when grants can change.

Before a Durable Object schema or class migration, test forward and rollback compatibility. Worker rollback does not rewind Durable Object storage or other bound resources.

## R2

Use R2 for object blobs and durable artifacts, not as a substitute for relational tenant authorization. R2 provides strong consistency for object operations, but caching layers can show older content until purge or expiry. Store immutable revisions where auditability matters and place mutable heads behind server authorization.

Object procedure:

1. Derive bucket and key prefix from canonical server state.
2. Validate content type, size, digest, retention, and overwrite policy.
3. Write immutable data first, then update the authorized pointer if needed.
4. Read back metadata or digest for a completion receipt.
5. Keep presigned URLs short-lived and scoped; never expose privileged R2 credentials.

## Queues

Use Queues when producers should finish independently of consumers or when bursts need smoothing. Delivery is at least once, so consumers must be idempotent. Configure batch size, batch timeout, retry delay, dead-letter handling, and concurrency from measured work rather than defaults alone.

Include an operation ID and stable deduplication key in each message. Commit downstream state before acknowledging. Classify retryable failures, cap attempts, and retain enough dead-letter metadata to repair without storing secret payloads in logs. A producer success proves enqueue acceptance, not downstream completion.

## Workflows

Use Workflows for durable multi-step jobs that need retries, waits, or resumability. Put non-deterministic I/O inside steps and give each step a stable name. Step retries require idempotent external effects. Pass small serializable state; store large artifacts in a bound store and pass immutable references.

Version changes must account for running instances. Before deployment, decide whether existing runs can continue, require compatibility code, or must be cancelled through a separately authorized operation. A Workflow is not a hidden scheduler for work the user did not authorize.

## MCP and OAuth

Public MCP tools should be separately useful without OAuth and contain no private data path. Private tools should answer anonymous calls with an RFC 9728 protected-resource challenge and reveal no account data.

For an authenticated tool call, verify:

- JWT signature from the configured issuer keys;
- exact issuer and resource/audience;
- expiry and other time claims;
- intended OAuth client;
- server-defined tool scope;
- current user, organization membership, agent assignment, and record grant;
- current revocation or generation state where the Guth contract uses it.

MCP discovery and OAuth consent are distinct. The consent UI must show the real client and requested access, preserve the authorization request through login, constrain redirects to registered callbacks, and return `Cache-Control: no-store`. Never use a service credential or a shared runtime-agent token as the hosted user's identity.

For interactive MCP UI, return strict versioned `structuredContent` plus a useful text fallback. Serve reviewed HTML resources and keep tokens out of the widget. Validate Host, Origin, CSP connect/resource origins, and the tool allowlist independently.

## Security gate

Review entrypoint confusion, authentication bypass, cross-tenant object access, SSRF, cache mixing, secret disclosure, unsafe redirects, replay, retry amplification, oversized bodies, and unbounded fan-out. Fix origins, routes, bindings, and upstream hosts in trusted configuration. Parse and canonicalize identifiers once, then use the canonical value through authorization and storage access.

For writes, require server-side permission and a stable operation ID; tool annotations and UI confirmation text are descriptive only. For reads, do not disclose private-object existence through status, timing, counts, or error detail. Rate controls limit abuse but do not replace authentication or tenant checks. Test the production Worker runtime because Node compatibility, local mocks, and browser CORS behavior can differ from the deployed edge.

## Observability

Capture the least data needed to diagnose a request: request/operation ID, Worker version, route/tool, status, duration, retry count, upstream class, and a bounded error code. Avoid access tokens, cookies, authorization IDs, secret binding values, notebook content, raw prompts, or personal payloads.

Define service-level signals before release: availability, latency, error rate, queue age/backlog, Workflow failures, Durable Object alarm failures, OAuth challenge/consent errors, and authorization denials. Sampling and retention are configuration decisions; recheck their current defaults and costs.

Live Tail helps diagnosis but is not durable evidence. Use version-tagged logs and a saved release receipt for audit claims.

## Secrets and configuration

Put secrets in Worker secrets or Secrets Store bindings and non-secret values in reviewed vars. Generate environment types from Wrangler. Use separate environments for distinct trust boundaries, and avoid inheriting a production secret into preview or local execution.

Secret rotation procedure:

1. Inventory consumers without reading secret values.
2. Add the replacement through the provider's secret mechanism.
3. deploy compatibility code if dual-read overlap is required;
4. verify the intended caller;
5. revoke the old credential;
6. verify denial with the old credential and record non-secret version evidence.

Never print a secret to prove it exists.

## Deploy and rollback

Before deployment, record the account, Worker, environment, routes, config and lockfile hashes, generated binding types, current version, intended version, migrations, and acceptance commands. Run typecheck, tests, build, Wrangler config validation/types, dry run, and route/security probes appropriate to the change.

A rollback creates a new deployment of an earlier Worker version and sends traffic to it. It does not undo Durable Object storage, R2 objects, KV/D1 data, queue deliveries, or external migrations. Cloudflare currently exposes only the latest 100 published versions for rollback and blocks some rollbacks when bound resources or Durable Object class migrations changed. Recheck those rules before relying on rollback.

After deployment, verify the exact hostname, public and private tool lists, security metadata, asset resource, negative authorization cases, logs, and previous-version rollback path. Stop or roll back when the release gate fails; repair data separately when a code rollback cannot restore it.


