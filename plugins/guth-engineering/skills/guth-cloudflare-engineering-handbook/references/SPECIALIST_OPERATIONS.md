# Cloudflare specialist operations

This reference adapts the saved candidate Cloudflare pack into a reusable operating checklist. It creates no provider authority and makes no qualification claim.

## Architecture review

Produce a one-page map with entry routes, handler ownership, bindings, data stores, authentication issuer/resource/client/scopes, tenant key, outbound origins, async delivery paths, observability, and rollback coupling. Mark every component `planned`, `configured`, `deployed`, or `live-verified`.

Challenge each primitive:

| Need | Default review question |
|---|---|
| Worker | Can the request remain stateless and bounded? |
| Durable Object | Which single logical key requires serialization or connection ownership? |
| R2 | Is this an object artifact with explicit tenant-key and retention rules? |
| Queue | Is duplicate delivery safe and is completion distinguishable from enqueue? |
| Workflow | Are every external effect and retry idempotent across durable steps? |
| MCP UI | Is executable content reviewed and is text fallback complete? |

## Security review

Trace an anonymous request, valid owner request, foreign-tenant request, revoked request, malformed payload, replayed operation, and upstream timeout end to end. Record the first enforcement point and prove denied requests do not reach private storage or leak existence.

Reject release when a bearer or cookie can reach UI/model output, a caller chooses an arbitrary origin/key/object, CORS substitutes for authorization, a private tool exists on a public adapter, or a mutable global holds user selection.

## Release readiness

Required evidence:

- clean source and reviewed diff in the named repository;
- exact Wrangler config, generated environment types, compatibility date, and lockfile;
- tests for handlers plus integration tests for real Worker behavior;
- dry-run bundle and startup result;
- route/asset/MCP/OAuth matrix with negative cases;
- current deployed version and previous stable version;
- data migration compatibility and explicit rollback limits;
- named approver for deployment, DNS, secrets, or OAuth effects.

Deployment authority must come from the user or controlling workflow. Read-only checks and dry runs do not confer it.

## Incident procedure

1. Fix the affected surface, UTC/local time, version, route, request IDs, and symptom.
2. Check provider status and current official limitations when relevant.
3. Compare current version/config to the last known good receipt without exposing secrets.
4. Bound impact by public/private route, tenant, region, queue age, Workflow state, and storage mutation.
5. Stop further effects through an authorized pause, route removal, consumer control, or rollback.
6. Verify recovery from the caller's surface and retain denial/security checks.
7. Separate code recovery from data repair; never assume rollback restores bound data.

## Qualification cases

A case passes only with executed evidence:

- public routes work while anonymous private tools challenge without data;
- wrong issuer, audience/resource, client, scope, tenant, and revoked grant deny;
- Queue duplicate delivery and Workflow step retry preserve one external effect;
- WebSocket reconnect/hibernation preserves authorized state;
- R2 tenant-key denial and digest/readback pass;
- logs support diagnosis without secrets or private content;
- previous Worker version can serve the current binding/data shape;
- supported MCP hosts render the reviewed resource or receive useful text fallback.

Passing cases qualify those cases only. Report gaps and dates.
