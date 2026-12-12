# Guth cross-client UI and snippet interoperability

Research date: 2026-09-11. Scope: current bounded local contracts plus official Anthropic, Apple, and Model Context Protocol material. `Implemented observed` means the cited local source describes an existing behavior or contract; it does not imply deployment or a supported provider integration.

| Concern | Implemented observed | Documented external capability | Guth proposal and decision boundary |
|---|---|---|---|
| Chat-first snippet UX | Tim's current direction says compact snippets/quick-access bubbles sit above the composer and open full sheets. It does not define a portable SwiftUI or HTML component API. | MCP Apps may render an interactive HTML UI inline when the host and server negotiate the extension. Claude documents inline cards and fullscreen interactive connectors. | Preserve the **intent** (compact summary -> full detail) in a host-neutral view descriptor. Each host selects its own renderer: native sheet, website route, or iframe view. |
| Existing Apple UI | Tim's Apple source is a native app integration lane; current source locates no sharable source-level snippet contract. | `WKWebView` embeds HTML/JS inside an Apple-native view. App Intents/WidgetKit expose app actions to Apple system surfaces. | SwiftUI/App Intent/Widget code stays in Apple targets. Reuse domain data, command descriptors, visual tokens, and test fixtures; do not attempt to execute SwiftUI in Claude or ChatGPT. |
| MCP interactive UI | No Guth MCP App view is observed. The hosted-plugin work plan calls for a reusable typed UI contract and interactive Library/agent-draft proof. | MCP Apps are a final optional extension: a tool predeclares a `ui://` HTML resource and host renders it in a sandboxed iframe, with JSON-RPC/postMessage communication. | Start with an HTML/TypeScript view bundle for `library.search` and `agent_draft.review`; register a plain structured/text fallback first. |
| Claude connector | No Guth Claude connector, OAuth setup, or directory listing is observed. | Claude supports interactive connectors on its documented clients; custom remote MCP is cloud-brokered and must be public-network reachable. Local Claude Desktop MCP is a separate route. | Treat Claude as a capability-negotiated host. Offer read-only public Library tools first; private notebook tools require per-user authorization and server enforcement. |
| ChatGPT/in-app browser | No Guth ChatGPT host integration is observed by this slice. | MCP Apps sources report ChatGPT support, but the optional extension and host behavior must be negotiated/tested at connection time. | Do not call a generic HTML page a ChatGPT-native app. Use the same descriptor plus an Apps-SDK/host adapter after the actual ChatGPT surface confirms supported fields and CSP/bridge behavior. |
| Browser on Guth website | The desktop design permits a supported browser/computer work surface and says it must show its actual control state. | An MCP App is not a general browser tab: it is a host sandboxed iframe. `WKWebView` is likewise an embedded web surface owned by the Apple app. | Guth website owns full routes and browser navigation. The MCP view gets an intentionally narrow frame/data contract and may request a host-approved external link. |
| UI to tool action | Existing AgentDoc contracts already separate payload, authority, approval references, effect gates, visibility, tenant, source and receipts. | MCP App tool calls traverse a host-controlled bridge; hosts may restrict tools and request consent. Claude warns that connector tools can act using granted service permissions. | The view only emits typed UI events. Server resolves identity, tenant, capability, effect gate, idempotency, and audit. It never receives service credentials or invokes arbitrary URLs/code. |
| Generated UI | No current arbitrarily generated UI execution system is observed. | MCP Apps require predeclared HTML resources and sandboxed rendering; Anthropic directory policy rejects hidden/obfuscated behavioral instruction and excessive context collection. | Agents may compose **data into a declared view schema**, choosing from reviewed registry components. They may not return executable JavaScript/Swift/HTML for a host to run as a privileged dynamic component. |

## Portable view contract (proposal)

Use JSON as data, with a versioned registry owned by Guth. The descriptor is an artifact/draft, never authority:

```json
{
  "schema": "guth.portable-view.v0.1",
  "view_id": "library-results",
  "revision": "2026-09-11.1",
  "intent": "browse_library",
  "presentation": { "preferred": "inline", "allows_fullscreen": true },
  "data_ref": { "kind": "tool_result", "schema": "guth.library.search-result.v0.1" },
  "tree": {
    "component": "ResultsTable",
    "props": { "title": "Library" },
    "children": [{ "component": "GuideRow", "repeat": "$data.items" }]
  },
  "actions": [{ "id": "open-guide", "kind": "tool", "tool": "library.get", "input_schema": "guth.library.get.v0.1", "effect": "read" }],
  "evidence": { "source_refs": [], "agentdoc_revision": null },
  "security": { "visibility": "PUBLIC", "sensitivity": "PUBLIC", "effect_gate": "NONE" }
}
```

Registry components are finite, reviewed and versioned: `SummaryCard`, `ResultsTable`, `GuideRow`, `EvidenceDrawer`, `AgentDraftSummary`, `FieldEditor`, `ApprovalPanel`, `ErrorState`, and `UnavailableState`. Props use a JSON Schema per component. Components may render different native controls, DOM elements, or host view primitives, but must preserve action IDs, validation, source/evidence display, and accessibility labels. View data is separate from the template; mutation is separate from approval.

This supports the existing compact-snippet/full-sheet pattern: `SummaryCard` renders as a quick bubble on Apple, an inline card in an MCP host, and a website card; `open-guide` opens a native sheet, host fullscreen view, or website route respectively. The **current reusable Guth contract** is the AgentDoc envelope/core-form boundary: source references, revision, visibility, sensitivity, authority class, effect gate, admission state, and receipt references. It can supply the data and audit metadata. It is not itself a visual component registry, so a `portable-view` schema and registry remain proposed work.

## What must not cross the bridge

- Native SwiftUI views, `WKWebView` delegates, app entitlements, App Intent implementations, widget extensions, local process access, and Apple signing remain Apple-app code.
- Iframe UI cannot read host cookies/local storage/DOM, access conversation history, or assume camera/microphone/tools are granted. It must use the host bridge and declared permissions only.
- A Claude/ChatGPT tool description, an MCP response, agent-generated text, and a UI click do not authorize writes. The server validates the exact tenant/user and requested capability at execution.
- Do not expose a local/private catalog to a remote Claude connector because a public website link exists in it. Apply visibility and tenant filtering before retrieval and again before action.

## Compatibility and fallback rules

1. Connect the MCP server and inspect negotiated host capabilities. Register/render `ui://` only if Apps support is actually advertised; retain the same structured response for text-only clients.
2. Keep UI state server-addressable by stable object/revision IDs. Never make iframe memory the source of truth; resume from the typed draft/revision.
3. Keep the public Library surface read-only. Private account/notebook or agent provisioning requires a server-side authenticated session, narrow scopes, typed approval/effect validation, idempotency key, and receipt.
4. Render the `UnavailableState` for unsupported component, stale descriptor, forbidden capability, lost connection, or schema mismatch. Provide a text/table alternative instead of silently approximating a write flow.
5. Gate host-specific code behind adapters (`mcp-app`, `guth-web`, `apple-native`, later `chatgpt-apps`), not provider checks scattered through reusable components.

## Practical proof and evaluation

Build one deterministic `library.search` tool that returns citable public guide revisions. Its reviewed `ResultsTable` view should work as (a) a Guth website route, (b) an MCP App where negotiated, and (c) an Apple `WKWebView` or native sheet adapter using the same data schema. Test:

- descriptor/schema validation and unknown-component rejection;
- host no-UI fallback; bridge unavailable; CSP-blocked asset; network/offline error; and version mismatch;
- tenant/visibility denial, expired authorization, denied consent, replayed idempotency key, and tool error rendered without leaked data;
- keyboard, screen-reader label/order and focus return after opening/closing detail;
- visual equivalence of content/evidence/actions across the three renderers, while allowing platform layout differences;
- measured component version, descriptor revision, host/client build, renderer, model/tool action, latency, errors, user corrections, and effect receipts.

Version each descriptor and registry component semantically. A breaking prop/action/data-schema/CSP change creates a new revision and compatibility matrix entry; retain a read-only migration adapter only when it is tested. Re-run the matrix after host SDK/client releases because MCP Apps is optional and client behavior can change independently.
