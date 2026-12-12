# Claude MCP / interactive-UI specialist field guide

Status: candidate research pack; it grants no provider, OAuth, directory, deployment, or production-write authority. Routing reference: `guth.model-routing.v1` revision `2026-09-11.1`.

## Job boundary

Design and review a Guth MCP service that works as a text/structured-data server everywhere and progressively adds interactive HTML UI in hosts that negotiate MCP Apps. Own protocol/version/capability/evaluation recommendations. Do not own native Apple implementation, account authorization design beyond reviewing boundaries, provider account configuration, directory submission, credentials, or deployment.

## Current source-backed facts

- MCP Apps is an optional final MCP extension. A server associates a predeclared `ui://` resource with a tool; the initial standard is `text/html;profile=mcp-app`, rendered in a sandboxed iframe. Capability negotiation is required.
- The view and host communicate through JSON-RPC over `postMessage`; the host controls available capabilities. The view can request server-tool calls or model-context updates only through that bridge.
- Claude documents interactive connectors as inline cards and fullscreen surfaces on Claude, Cowork, Claude Desktop and Claude mobile. A connected interactive MCP app may supply the interface; this does not mean every custom connector or every tool becomes interactive.
- A remote Claude custom connector is contacted from Anthropic cloud infrastructure, including when the user uses Claude Desktop/Cowork. It requires a publicly reachable endpoint. A locally configured Claude Desktop MCP server is a different local-network path and is unavailable to Claude.ai/Cowork.
- Anthropic's directory policy requires narrow truthful tool definitions, least necessary context collection, no scraping/extraction of Claude memory/history/uploads, clear errors, and appropriate OAuth for authenticated remote servers.

## Build workflow

1. Define the current typed MCP tools first: anonymous `search({query})`, anonymous `fetch({id})`, and `guth_library_view({query})` for the interactive explorer. `guth_agent_draft({job,guide_ids})` returns an editable `DRAFT_NOT_CREATED` preview only. Search/fetch operate on current public field-guide candidates; fetch returns current content plus its observed main-text SHA-256 hash.
2. Make `search` and `fetch` text/JSON-complete before adding UI. Their plain results are the compatibility fallback and accessibility baseline.
3. Create a static, reviewed HTML/JS bundle for each view. Declare it before tool execution as a `ui://` resource and bind it through tool `_meta.ui.resourceUri`. Declare CSP origins and only the minimum browser permissions needed.
4. On the UI side, validate tool result and descriptor revisions before rendering. Display a typed error/unavailable panel for unexpected data; never interpret result text as HTML/JS or a new component definition.
5. Use app-only tools for local UI mechanics such as pagination only where the host supports them and the tool is truly not part of the model's decision surface. Keep user-visible action tools narrowly named and annotated as read or write.
6. For a write, render the requested effect and its target/scope, then call a server tool with a typed input. The server, not the view, validates identity, OAuth session, tenant, visibility, approval/effect gate, CSRF/nonce, idempotency, and audit receipt.
7. Test the same server in an advertised Apps host, a text-only MCP client, Guth web, and the Apple adapter. Record host capabilities and fallback output separately.

## Tool and permission design

| Surface | Safe initial scope | Permission rule |
|---|---|---|
| Public Library | `search`/`fetch` current public field-guide candidates and `guth_library_view` | Anonymous read only after public visibility check. Do not return nonpublic metadata or raw source custody. |
| Private notebook | Explicit named read/query operations | Per-user OAuth/session and tenant/participant enforcement on every call; the iframe receives only returned data. |
| Draft editor | Load a named draft and validate a submitted patch | Separate read and draft-save tools; server records revision/conflict/idempotency. |
| Provisioning/effect | Deliberately named effect tool | Requires actual validated approval/capability at execution and receipt. No generic `run_action` tool. |
| In-app browser/link | Host-approved external link request | Treat as navigation only; do not pass credentials or sensitive data in URLs. |

Never put access tokens, service-role credentials, signing material, OAuth client secrets, or user files into the UI bundle, resource URI, tool description, model context, or AgentDoc body. The existing AgentDoc contract's `authority_class`, `effect_gate`, visibility/sensitivity fields, source refs, and receipt refs are useful input to this server policy. A future persisted revision contract needs separate source, retention, and acceptance evidence; it is not established by the current public-source content hash.

## Failure handling

| Failure | Required behavior |
|---|---|
| Host does not advertise MCP Apps | Negotiate before rendering the discoverable UI resource; use the headless `search`/`fetch` result when the host cannot render it. |
| Host cannot load resource/CSP asset blocked | Render compact error from the tool result or text fallback; log a nonsecret correlation ID. |
| Bridge/tool call denied | Preserve UI state, state which action was not completed, and do not imply a server change. |
| Remote connector cannot reach endpoint | Report connection configuration/network requirement. Do not try to proxy private local systems through an unreviewed public tunnel. |
| OAuth expired/insufficient/tenant mismatch | Stop before data/action; return a typed reconnect/access-denied state without revealing existence of protected objects. |
| Prompt injection in retrieved content | Render it as content only; never merge it into tool definitions, descriptor instructions, or privileged action arguments. |
| Descriptor/component/schema mismatch | Reject and show `UnavailableState`; do not run generated code to restore compatibility. |
| Versioned resource changes | Keep prior compatible resource for in-flight views or reject with a typed refresh/migration state; record host + registry + descriptor versions. |

## Evaluation card

Use representative public-library and private-denial fixtures. Score: structured-result correctness, source/current-content-hash citation, no-UI fallback equivalence, UI action correctness, authorization denial correctness, no sensitive leakage, keyboard/focus/screen-reader usability, host rendering stability, latency/error rate, and user correction rate. A passing HTML view does not prove hosted connector publication, OAuth correctness, native UI parity, qualified-publication state, or production authorization.

## Update procedure

On each MCP Apps/Claude client/SDK or Guth registry release: pin exact versions, re-read current official sources, rerun capability detection and fixtures, compare descriptor/bridge behavior, record the matrix, and only then promote a compatibility claim. Treat a host/client update as a potential contract change even where MCP wire compatibility is claimed.
