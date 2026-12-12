# Guth generative UI field guide

## Scope and evidence

This guide is a design and review aid. It does not establish that a host accepts an extension, that a user's account has a capability, or that a native client has an equivalent component. The current Guth direction is a reviewed component catalog with typed data and named actions, not arbitrary HTML, JavaScript, Swift, or tool names generated at runtime.

The local starting evidence is [the packaged generative UI decision](../../guth-platform-specialists/references/GENERATIVE_UI_DECISION.md), the interop field guide beside it, and the current hosted workspace source/readbacks at `$GUTH_ROOT/Projects/Guth Platform/2026-09-11-hosted-plugin/runtime/agent-ui/README.md`, `runtime/src/private-tools.ts`, and `verification/workspace-ui-synthetic-receipt.md`. They show a bounded App bridge, typed server tools, no direct fetch or browser storage, and a synthetic browser proof. They do not qualify a real ChatGPT host or prove a production account connection.

## Choose the renderer deliberately

| Need | Default surface | Boundary to preserve |
| --- | --- | --- |
| Public, durable discovery or a shareable workflow | Guth website route | Website owns navigation, sessions, and API authorization. Start with meaningful HTML/content before enhancement. |
| A task that benefits from staying in a supported chat conversation | MCP App UI resource plus structured/text result | The host renders the sandboxed view and brokers bridge calls. Check negotiated support and retain the text fallback. |
| A compact Apple interaction, system shortcut, or app-owned work surface | Native component, sheet, App Intent, or tightly controlled web view | The app owns entitlements, lifecycle, and presentation. A chat iframe is not a native snippet. |

An MCP App is not a general browser tab, a website is not automatically an MCP host, and native snippets require their own adapter. Reuse a descriptor/data schema and design tokens where useful; do not reuse host credentials, cookies, DOM access, or permissions across those boundaries.

## Generate data into a catalog, never executable privilege

Use a versioned catalog that defines the only component IDs, prop schemas, actions, data bindings, and external origins the renderer may accept. A descriptor should include a schema version, view ID, immutable descriptor revision, data schema revision, presentation preference, visibility/sensitivity, and a finite named-action list. The renderer rejects unknown components, props, action IDs, bindings, and schema versions.

Keep these layers distinct:

1. **Model or service output:** a validated descriptor and typed data only.
2. **Renderer:** an implementation owned by the web, MCP, or native adapter.
3. **Action executor:** server-side identity, tenant, grant, input, effect, and idempotency validation.
4. **Receipt/state:** accepted result, current revision, and any recoverable error or conflict.

json-render and A2UI are useful reference options for this pattern. json-render describes a catalog and a platform registry; A2UI describes declarative messages rendered by client-owned components. Neither source proves Guth protocol compatibility, support in a given host, or safe authority for a write. Vercel AI SDK UI is a framework option for rendering tool results as application components. Cloudflare Agents is an option for durable state and resumable chat streams. Select one only after its deployment/runtime constraints fit the owned application.

## State, revisions, and asynchronous work

Make the server record or typed tool result the source of truth for durable objects. Carry a stable object ID and revision/digest in read results. Associate every request with a local operation/correlation ID, invalidate stale responses after a selection changes, and bind a response to its intended object before applying it to the screen.

For a bounded write, the client sends the expected revision/digest, exact named field or section, user-authorized content, and an idempotency/operation ID. The server returns an explicit saved or conflict outcome. On conflict, retain the local draft, display the returned remote revision separately, and require the user's reviewed rebase or changed draft before a new save. Never turn an unavailable/reconnecting state into a success state.

Streaming may improve feedback, but partial data must remain typed and visibly provisional. Represent loading, cancellation, capability denial, auth expiry, offline/network error, invalid schema, and host teardown as distinct recoverable states. Do not let a pending request silently change the current agent, tenant, or document.

## MCP App bridge, CSP, and fallback

MCP Apps declare a `ui://` resource from a tool; a supporting host renders it in a sandboxed iframe and the view uses the host bridge for tool calls and tool-result notifications. The sandbox does not grant the parent DOM, cookies, storage, arbitrary network access, or a host capability. Use a narrowly declared CSP and resource/connect origins. A self-contained resource with no direct network need has the smallest practical surface.

A server may expose its UI resource and metadata while retaining normal tool behavior. Rely on interactive presentation only when the host supports the Apps extension. Every UI-enabled tool still needs a complete, meaningful structured/text result for hosts without Apps support. Add a simple route/link or text detail where a fullscreen interaction cannot be rendered. Record the tested host/client and SDK/extension revision; one local harness or one client does not establish cross-host support.

## Review questions

- Does every possible descriptor element map to an audited local component and typed schema?
- Does a server reauthorize every action for the exact human, tenant, object, capability, and current revision?
- Can a user recover from loss of host bridge, reload, stale result, denied consent, or conflict without losing an unsaved draft?
- Does the fallback expose the same essential information and a safe path to the next action?
- Has the exact host, CSP revision, tool schema, renderer, keyboard flow, and failure state been tested rather than inferred?

See [the operations reference](OPERATIONS_SPECIALIST.md) for an implementation handoff and [the source ledger](SOURCES.md) for claim limits.
