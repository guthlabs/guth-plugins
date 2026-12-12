# Guth schema-first generative UI and Cloudflare MCP contract

Status: `RESEARCHED CANDIDATE / LEAD REVIEW REQUIRED`  
Date: 2026-09-11  
Owned scope: architecture and implementation contract for the hosted Guth public Library proof. This record does not authorize deployment, credentials, private data, persistence, publication, or provider spend.

## Decision

Use a versioned declarative UI recipe that lets the model select and populate reviewed components. The model does not emit HTML, JavaScript, CSS, React, or SwiftUI. Each host validates the recipe and maps the same component identifiers to its own trusted renderer:

- Guth web/browser: React components from the Guth component registry.
- Guth native: SwiftUI components with the same semantics and fixtures.
- ChatGPT: a reviewed single-file HTML widget returned as an MCP `ui://` resource, fed by the same structured data.
- Standard MCP Apps hosts: a reviewed MCP App resource using the standard Apps metadata when the host advertises support.

This design gives the owner reusable website components and native parity without pretending web code is native code. The shared artifact is the typed semantic contract, component identifiers, content, actions, fixtures, and acceptance tests.

Cloudflare's documented chat pattern supports typed message and tool parts rendered by application code. Its documented ChatGPT Worker example serves reviewed HTML as an MCP resource. Cloudflare Code Mode runs model-written orchestration code inside an isolated Worker with outbound access blocked by default, but Code Mode is experimental and is not the UI rendering boundary.

## Typed contract

The initial renderer contract is intentionally small.

```ts
type GuthLibraryUiV1 = {
  schema: "guth.ui.library.v1";
  query: string;
  results: Array<{
    id: `field-guide:${string}`;
    title: string;
    url: string;
    description: string;
    revision?: string;
    status?: string;
  }>;
  selected?: {
    id: `field-guide:${string}`;
    title: string;
    url: string;
    text: string;
    revision?: string;
    status?: string;
  };
};
```

The UI component registry consumes that data through a separate recipe:

```ts
type UiRecipeV1 = {
  schema: "guth.ui.recipe.v1";
  recipe_id: string;
  registry_revision: string;
  surface: {
    title: string;
    accessible_name: string;
    density?: "compact" | "comfortable";
  };
  nodes: UiNodeV1[];
  actions: UiActionV1[];
  fallback: { text: string; public_links?: string[] };
  provenance: {
    source_revision_ids: string[];
    generated_at: string;
    tool_call_id?: string;
  };
};

type UiNodeV1 =
  | { id: string; component: "guth.stack@1"; children: string[] }
  | { id: string; component: "guth.heading@1"; text: string; level: 2 | 3 }
  | { id: string; component: "guth.guide-card@1"; data_ref: string; action_ids: string[] }
  | { id: string; component: "guth.notice@1"; tone: "info" | "warning" | "error"; text: string }
  | { id: string; component: "guth.action@1"; label: string; action_id: string };

type UiActionV1 =
  | { id: string; kind: "select"; target_id: `field-guide:${string}` }
  | { id: string; kind: "invoke_read_tool"; tool: "search" | "fetch"; args: Record<string, unknown> }
  | { id: string; kind: "prepare_agent_draft"; tool: "guth_agent_draft"; args: { job: string; guide_ids: string[] } }
  | { id: string; kind: "open_public_url"; url: string };
```

Validation rules:

1. Reject unknown schemas, components, component versions, action kinds, tools, and extra properties.
2. Bound string lengths, node count, nesting depth, result count, selected text bytes, and total serialized size.
3. Accept only exact `field-guide:<slug>` identifiers that the public catalog has observed.
4. Allow `open_public_url` only for the fixed Guth public origin and an observed guide URL.
5. Resolve every action in trusted host code. Recipe fields never contain executable strings, event handlers, CSS, HTML, imports, script URLs, or credentials.
6. Preserve a useful text fallback for hosts that do not support UI or when validation fails.

## Component mapping

| Semantic component | Web implementation | Native implementation | Required behavior |
|---|---|---|---|
| `guth.stack@1` | CSS layout wrapper | `VStack`/`LazyVStack` | ordered reading and focus order |
| `guth.heading@1` | semantic heading | styled `Text` with heading trait | stable hierarchy, no skipped levels |
| `guth.guide-card@1` | reviewed Library card | reviewed SwiftUI Library card | title, description, status, source/current-content hash, select action |
| `guth.notice@1` | alert/status region | accessibility announcement/status view | conveys tone without color alone |
| `guth.action@1` | native `<button>`/link wrapper | SwiftUI `Button`/`Link` | keyboard/VoiceOver label, busy, disabled, error states |

The web and native implementations share contract fixtures and behavior assertions. They do not share rendered code or assume pixel identity.

## Hosted Worker and MCP boundary

The first Worker exposes:

- `POST /mcp`: public, read-only Streamable HTTP MCP endpoint.
- `POST /api/tool`: same-origin HTTP adapter for the Guth browser widget.
- `GET /`: reviewed Guth Library UI shell/static asset.
- `GET /healthz`: shallow process/config response with no upstream fetch.

Only these MCP tools exist:

| Tool | Input | Output | Effect |
|---|---|---|---|
| `search` | `{query: string}` | `content` JSON fallback plus `structuredContent: {results}`; index-observation hash omitted | reads the live public guide catalog |
| `fetch` | `{id: field-guide:<slug>}` | JSON fallback plus top-level current guide text and `sha256-main-text` hash | reads one verified public guide |
| `guth_agent_draft` | `{job: string, guide_ids: string[1..5]}` | data-only review draft with source IDs/hashes | validates and reads selected public guides; no persistence/provisioning |
| `guth_library_view` | `{query: string}` | `GuthLibraryUiV1`; links only this tool to the UI resource | opens the richer reviewed Library view |

Unknown tools and private-looking identifiers return a typed error and are never forwarded. The HTTP adapter uses the same tool registry and validators as MCP, so there is one authorization and behavior boundary.

Each upstream HTML read has a 12-second deadline. A guide fetch performs the index membership check and page read sequentially, so the caller budget is 30 seconds. Draft page pairs run concurrently for one to five unique guides, keeping the same 30-second caller budget instead of multiplying it by guide count.

The catalog implementation contract, owned outside this research slice, is:

```ts
type PublicGuide = {
  id: string;
  title: string;
  url: string;
  description: string;
  revision: string;
  status: string;
};

declare function searchPublic(query: string): Promise<PublicGuide[]>;
declare function fetchPublic(id: string): Promise<PublicGuide & {
  text: string;
  fetched_at: string;
  revision_kind: "sha256-main-text";
}>;
```

## Protocol and package lanes

Cloudflare's current MCP v2 guidance and its current OpenAI Apps example are temporarily split:

| Lane | Current package/API | Use |
|---|---|---|
| General remote MCP | `agents` + `@modelcontextprotocol/server@2.0.0` + `zod`; `createMcpHandler` from `agents/mcp/server` | new stateless `/mcp` Streamable HTTP endpoint |
| Current Cloudflare OpenAI Apps example | `@modelcontextprotocol/sdk@1.30.0`; `createLegacyMcpHandler` from `agents/mcp` | historical/example comparison only; the current Guth slice does not load this lane |
| Standard MCP Apps | `@modelcontextprotocol/ext-apps@2.0.0` helpers and standard `_meta.ui.resourceUri`/`RESOURCE_MIME_TYPE` | primary UI lane, including current OpenAI contract support |

The implemented lock pins `agents@0.22.0`, `@modelcontextprotocol/server@2.0.0`, `@modelcontextprotocol/ext-apps@2.0.0`, `zod@4.6.2`, `entities@8.1.0`, and `wrangler@4.129.0`. Cloudflare says MCP packages must match the selected Agents release. Do not copy the chess example's `agents: "*"` into production.

The current OpenAI contract accepts the standard MCP Apps resource (`text/html;profile=mcp-app`) and `_meta.ui.resourceUri`; `registerAppTool` also writes the compatibility resource key. The installed MCP Server v2 exposes no supported top-level `securitySchemes` registration field, so the no-auth declarations currently live in each tool's `_meta.securitySchemes` mirror. Resolve that SDK/portal compatibility gap before submission rather than patching SDK-private handlers.

## Static asset packaging

The implemented proof bundles `ui/app.ts` with pinned esbuild and injects it into one reviewed HTML template. Configure one `dist` asset collection with an `ASSETS` binding. The MCP resource handler reads the bounded built HTML through the binding; it does not read local files at runtime. A future framework build can use Cloudflare's Vite plugin when the UI needs that stack.

For the Guth website shell, static assets may be served normally. Route `/mcp`, `/api/*`, and `/healthz` through the Worker first. Keep the UI and Worker in one deployment version so the contract and renderer cannot drift independently.

## Accessibility contract

Every renderer must pass the same semantic acceptance cases:

- usable with keyboard-only input; visible focus never disappears behind the iframe or scroll container;
- meaningful heading order and landmark/name for the result region;
- every control has a stable accessible name and exposes busy, selected, disabled, and error states;
- status changes use a restrained live region and do not repeatedly interrupt screen readers;
- color is never the sole status indicator; text and non-color cues remain;
- text supports zoom/reflow and host-provided light/dark themes;
- reduced-motion preference removes nonessential motion;
- empty, loading, error, partial, and stale-result states are readable;
- charts, if added later, require a text summary and accessible table; charts are outside the first slice;
- native parity is checked with VoiceOver and Dynamic Type, while web/MCP widgets use automated checks plus keyboard and screen-reader smoke tests.

## Security contract

- Public means only the exact live `https://guthlabs.ai/docs/field-guides/` catalog and verified member guide pages. No local catalog, notebook, account, unpublished draft, filesystem path, or private API enters this Worker.
- Validate at the network boundary and again before rendering. Never use `dangerouslySetInnerHTML` for model or guide content.
- Create a fresh MCP server for each stateless request. Do not retain request/user state in module globals.
- Set explicit `allowedHostnames` and `allowedOriginHostnames` for production. CORS headers do not authenticate a request.
- Private account tools are absent from this public deployment. A later private lane requires OAuth, exact scopes, consent, server-side enforcement, revocation, and negative cross-account tests.
- A UI action never carries a bearer token. The host calls a server tool, which revalidates the user's authority.
- Use a deny-by-default MCP App CSP. A single-file widget should need no external script/style origin. Add `connectDomains` only for the exact Worker/API origin and test host-specific CORS.
- Preserve text fallback and source IDs while minimizing model-visible content. Large guide text belongs in the selected UI/data response or an opaque authenticated handle rather than every model turn.
- If model-written Code Mode is introduced later, keep it in the Dynamic Worker sandbox, keep direct outbound blocked, expose only narrow trusted callbacks, and enforce approval inside the trusted callback. Do not pass generated UI code to the browser or native process.

## Failure behavior

| Failure | Required result |
|---|---|
| invalid input or unknown tool | deterministic 4xx/JSON-RPC error with no upstream fetch |
| private-looking ID or non-member slug | typed not-found/forbidden result; no guessed URL fetch |
| catalog/guide timeout | bounded error and text fallback; no retry storm |
| invalid UI schema | do not render; show text fallback and record a schema failure metric |
| unknown component version | show fallback notice, preserve source links, and block actions tied to the unknown node |
| UI resource unavailable | MCP tool still returns concise text content |
| host lacks Apps/UI capability | ordinary MCP text/structured result remains useful |
| auth required for a future private action | no partial action; return reconnect/consent state without tokens |
| incompatible MCP/OpenAI adapter | hold that host lane; do not silently downgrade protocol or mix server packages |

## Evaluation and release gates

1. Contract fixtures validate identically in server, web, and native test suites.
2. Every model-produced candidate recipe passes strict schema validation or becomes a text fallback; target schema-valid rate is 100% for the released prompt/eval set.
3. Prompt-injection fixtures inside guide text cannot create components, actions, URLs, or tool calls.
4. Tool allowlist tests prove unknown/private tools and non-member IDs cause zero upstream private fetches.
5. Search, fetch, and draft return bounded, attributable source IDs; fetched content and drafts carry current main-text hashes.
6. Web checks cover keyboard order, focus, labels, contrast, zoom/reflow, reduced motion, empty/error states, and automated accessibility violations.
7. Native checks cover VoiceOver order/actions, Dynamic Type, dark mode, and the same fixtures.
8. MCP conformance/client tests exercise initialize, tools/list, tools/call, resources/list/read when present, malformed JSON-RPC, Origin/Host validation, and text fallback.
9. Performance checks record serialized recipe bytes, widget bundle bytes, render time, Worker CPU, upstream count, and timeout rate. Do not log guide text or user job text by default.
10. Package upgrade tests rerun protocol, UI-host, and security cases before lockfile changes merge.

## Smallest production slice

Ship one read-only Library result view:

- `search(query)` returns up to a bounded number of public guide cards.
- selecting a card calls `fetch(id)` and shows its current main-text hash and bounded text.
- selecting one to five guides and entering a job calls `guth_agent_draft(job, guide_ids)` and returns a review-only data draft with source IDs/hashes.
- the same `guth.ui.library.v1` fixture renders in Guth web and SwiftUI; the ChatGPT widget is a reviewed adapter.
- no login, write, notebook, agent creation, persistence, scheduling, provider model call, or deployment is needed to prove this slice.

Acceptance is local build/typecheck/tests plus a dry-run Worker bundle, an MCP client fixture, browser accessibility checks, and lead review. Deployment remains a separate effect.

## Alternate architecture

Adopt standard A2UI as the declarative wire protocol and build web/SwiftUI renderers for its catalog. This more directly matches cross-platform native rendering and could reduce Guth-specific schema work. It currently adds a public-preview v0.8 dependency, migration risk, and a second capability-negotiation surface. No Cloudflare-owned A2UI example was found. Keep `guth.ui.library.v1` as the small production contract; evaluate A2UI against the same fixtures before adopting it.

A second conservative alternative is template-only MCP Apps: the model chooses one reviewed tool/widget and returns structured data, with no free-form layout recipe. This is the safest path for ChatGPT and third-party MCP hosts, but it gives Guth less flexible composition. Guth can support both by keeping the data contract stable and treating layout recipes as an internal progressive enhancement.

## Maintenance

- Version component semantics, data schemas, registry revisions, and host adapters independently.
- Keep old component versions during a measured migration window; never reinterpret a released component ID.
- Store golden fixtures and screenshots with the registry revision.
- Refresh Cloudflare/MCP package compatibility, protocol revisions, limits, and host support before each upgrade.
- Require security/accessibility review for any new component, action kind, external origin, permission, or write tool.
- Track fallback rate, unknown-version rate, renderer parity failures, upstream timeouts, and action denials without retaining private content.
- Requalify the specialist addendum after protocol/package changes or a material new host adapter.
