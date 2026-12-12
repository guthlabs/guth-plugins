# Field guide: composing Guth UI across web, chat hosts, and Apple

This guide converts the current product direction into an implementable boundary. Guth chat remains home; quick snippets open fuller detail. The reusable unit is a typed view descriptor plus data/action contracts. It is neither executable agent output nor a portable native view binary.

## Architecture

```mermaid
flowchart LR
  A[Agent or service] --> D[Portable view descriptor + data refs]
  D --> R[Reviewed component registry]
  R --> W[Guth website renderer]
  R --> M[MCP HTML/iframe renderer]
  R --> N[Apple native sheet or WKWebView renderer]
  M -->|typed bridge action| S[Server tool]
  W -->|typed API action| S
  N -->|typed API/App Intent action| S
  S -->|tenant + capability + effect gate + receipt| X[Durable change]
```

## Descriptor rules

Every descriptor carries `schema`, `view_id`, immutable `revision`, component tree, data-schema ref, named actions, expected presentation, source/evidence refs, visibility/sensitivity, and effect classification. A server accepts only schemas and component IDs in its registry version. It validates props, action input, data size, object revision, visibility, and locale/timezone before emitting a renderer payload.

The component registry, not a model response, determines implementation. Generative work may select a registry layout and fill typed data such as guide titles, citations, fields, validation messages, and image URLs allowed by policy. It cannot introduce a `<script>`, remote URL, native selector, new tool name, or action parameter expression. Any registry expansion follows review, schema, renderer implementation, CSP review, accessibility tests, host tests, and version release.

## Renderer choices

| User need | Guth web | MCP host | Apple app |
|---|---|---|---|
| Compact snippet | Web card/bubble | Inline HTML card where supported | Native compact card/bubble |
| Full guide/draft | Website route/panel | Host fullscreen mode if available; otherwise link/text detail | SwiftUI sheet/detail view or controlled `WKWebView` |
| Browse live public content | Website API | Read-only MCP tool plus view | App API or web view |
| System shortcut/widget | N/A | N/A | App Intent/WidgetKit action, with app-owned state/refresh behavior |
| Native work surface | Browser/authorized computer feature only | Not supplied by the iframe | Native target with app permissions |

`WKWebView` is useful when the HTML renderer is the best sharing mechanism inside the Apple app; it still needs its app-owned configuration, navigation policy, content/security handling, and lifecycle. Widgets/App Intents should call documented app functionality and never become an alternate general MCP renderer.

## Existing contract reuse

Reuse the local AgentDoc envelope and core-form semantics for every data/action record: stable IDs/revisions, producer/correlation, source refs, visibility/sensitivity, authority/effect state, admission state, and receipts. Its human-view projection idea maps well to `SummaryCard`, evidence disclosure, and receipt inspector. The current Apple notebook gives the behavior contract — snippets/quick-access bubbles above chat opening full sheets — but no source-level reusable snippet interface was located in the bounded inventory. The view schema and registry are therefore an explicit proposal, not a refactor claim.

## Release sequence

1. Inventory actual host capabilities at connection time and record them.
2. Ship one public read-only result schema and text output.
3. Add a reviewed descriptor and HTML resource with an in-app fallback.
4. Build website and Apple renderers from the same descriptor/data fixture.
5. Add one named user action with read-only semantics, then validate host bridge behavior.
6. Only after per-user server authorization and effect validation are tested, add a narrow write flow with review/receipt.
7. Publish a compatibility table keyed by host/client/SDK, registry, descriptor, result schema, and CSP revision.

## Required verification

- Valid/invalid JSON descriptors, unregistered component/action rejection, and migration fixtures.
- Text-only tool output matches meaningful information in every supported renderer.
- Public/private/tenant fixtures prove deny-before-disclose behavior.
- Sandboxed iframe cannot rely on parent DOM/cookies/storage; all data/tool actions use the bridge.
- CSP, network loss, iframe reload, external-link denial, OAuth expiry, server 4xx/5xx, stale revision and tool-consent denial show explicit recoverable states.
- Native presentation preserves focus and draft across opening/closing full sheets; web/MCP keyboard controls and accessible names match the descriptor.
- App Intent/widget actions exercise app-target/state-refresh behavior separately from MCP UI tests.

## Claims to avoid

Do not say ChatGPT or Claude runs Guth native UI, that an MCP App has browser/computer control, that a successful UI render validates an account permission, or that an App Intent gives an agent arbitrary Apple-app control. Do not claim cross-client parity until exact host versions and all renderer/action fixtures pass.
