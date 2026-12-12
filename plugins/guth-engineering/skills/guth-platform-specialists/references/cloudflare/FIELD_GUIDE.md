# Field guide: Cloudflare-hosted Guth UI and MCP

Status: `CANDIDATE`  
Use with the existing `candidate-cloudflare-lead-20260907-v1` pack and the implementation contract in this folder.

## Choose the surface

| Need | Start with |
|---|---|
| Guth browser/chat only | typed `guth.ui.*` data + trusted React component registry |
| Guth native parity | same data/recipe fixtures + SwiftUI component registry |
| plain remote tools | stateless MCP v2 `createMcpHandler` over `/mcp` |
| ChatGPT widget today | standard MCP Apps resource and metadata, with current OpenAI compatibility fields only where documented |
| portable MCP Apps host | standard `_meta.ui.resourceUri`, Apps resource MIME, capability negotiation, text fallback |
| many dependent tools | consider Code Mode only for orchestration in an isolated Worker; keep the renderer schema-first |

## Minimal package posture

For the new stateless public MCP endpoint, Cloudflare currently documents:

```text
agents
@modelcontextprotocol/server@2.0.0
zod
```

The tested proof pins `agents@0.22.0`, `@modelcontextprotocol/server@2.0.0`, `@modelcontextprotocol/ext-apps@2.0.0`, `zod@4.6.2`, `entities@8.1.0`, and `wrangler@4.129.0`. The Cloudflare chess example still demonstrates the legacy SDK v1 lane; do not load that lane into this v2 server unless a separately tested host requires it.

The example UI stack currently uses React 19, Vite 8, the Cloudflare Vite plugin, Wrangler 4, and `vite-plugin-singlefile`. Treat repository ranges as examples. Release from exact lockfile versions.

## Minimal route layout

```text
GET  /             reviewed Library UI
GET  /healthz      shallow health/config response
POST /api/tool     same-origin adapter: search | fetch | guth_agent_draft | guth_library_view
POST /mcp          stateless Streamable HTTP MCP
```

Keep a single handler registry:

```ts
const PUBLIC_TOOLS = {
  search: handleSearch,
  fetch: handleFetch,
  guth_agent_draft: handleAgentDraft,
  guth_library_view: handleLibraryView,
} as const;

export async function callPublicTool(name: string, input: unknown) {
  if (!Object.prototype.hasOwnProperty.call(PUBLIC_TOOLS, name)) {
    throw new PublicToolError("unknown_tool", 404);
  }
  return PUBLIC_TOOLS[name as keyof typeof PUBLIC_TOOLS](input);
}
```

Each handler validates input before touching the catalog. `fetch` accepts only `field-guide:<slug>`. `guth_agent_draft` accepts a bounded job and one to five unique IDs, fetches each through the same catalog membership gate, and returns review-only data.

The current catalog bounds each upstream HTML read at 12 seconds. Fetch needs an index read followed by a page read; run draft guide pairs concurrently and give the browser adapter a 30-second end-to-end timeout. A caller timeout shorter than the bounded two-read path is a contract bug.

## Structured tool result

Return a JSON-compatible model-readable fallback and the same structured value. For the UI-linked `guth_library_view` tool:

```ts
return {
  content: [{ type: "text", text: `${results.length} public guides found.` }],
  structuredContent: {
    schema: "guth.ui.library.v1",
    query,
    results,
  },
};
```

The renderer switches on `schema`, validates the whole object, and renders only registered components. Unknown data becomes the text fallback.

## UI resource pattern

Declare the reviewed `ui://guth/library/v1.html` resource, link only `guth_library_view` through `_meta.ui.resourceUri`, and return `text/html;profile=mcp-app`. Search, fetch, and draft remain useful headless tools.

Build the UI into one HTML file when practical. The Worker reads it through its `ASSETS` binding:

```ts
const htmlResponse = await env.ASSETS.fetch(new URL("/index.html", request.url));
const html = await htmlResponse.text();
```

This read is safe only for a known bounded asset. Do not buffer unbounded upstream content.

Configure static assets and route dynamic endpoints through the Worker:

```jsonc
{
  "$schema": "./node_modules/wrangler/config-schema.json",
  "name": "guth-library-mcp",
  "main": "src/index.ts",
  "compatibility_date": "2026-09-10",
  "compatibility_flags": ["nodejs_compat"],
  "assets": {
    "directory": "./dist",
    "binding": "ASSETS",
    "run_worker_first": ["/", "/mcp", "/mcp/*", "/api/*", "/healthz"]
  }
}
```

Validate this shape against the installed Wrangler schema and run `wrangler types`; do not hand-write a drifting `Env` interface.

## Local development and verification

Use only fixture/public data for the first pass:

```text
npm ci
npm run typecheck
npm test
npm run build
npx wrangler types --check
npx wrangler deploy --dry-run
npx wrangler check startup
npm run dev
```

Exercise:

1. `GET /healthz` and `GET /`.
2. `POST /api/tool` for all four tools, malformed input, unknown tool, private-looking ID, duplicate IDs, too many IDs, timeout, and upstream failure.
3. MCP initialize, tools/list, each tools/call, malformed JSON-RPC, unsupported method, missing/invalid Origin and Host, and text fallback. The installed Agents handler validates localhost and `workers.dev` Host/Origin defaults; pin the production custom hostname after its exact URL exists.
4. UI loading, empty, results, selected, draft, error, keyboard, focus, zoom/reflow, light/dark, and reduced-motion states.
5. A prompt-injection string placed inside guide text; confirm it remains text and cannot add an action, URL, or tool call.

Local workerd is close to production, but a host-specific ChatGPT/MCP Apps rendering result still needs a real host test before compatibility is claimed. A dry run is not a deployment.

## Security review

- The source origin is fixed to `https://guthlabs.ai`; redirects are rejected and catalog membership is checked before guide fetch.
- Public tool names and schemas are declared at build time.
- Tool annotations describe effects but never replace authorization.
- Production MCP handler configuration names allowed Host and browser Origin hostnames. Wildcard CORS is not auth.
- The widget receives data, never access tokens. All actions return through the server registry.
- Standard MCP Apps CSP declares the exact connect/resource origins and requests no camera, microphone, geolocation, or clipboard permission for the Library slice.
- Logs record request IDs, tool names, status, duration, result count, current-content hashes, and error codes. Avoid full guide text and user job content.
- No private/account tools exist in the public Worker bundle.

## Accessibility review

Use real semantic controls. Preserve source/current-content-hash text in the reading order. Keep the selected card state programmatic. Move focus only after explicit navigation; announce asynchronous result/error changes once. Test empty and error states. Web tests include keyboard and an automated accessibility pass; native tests include VoiceOver and Dynamic Type. Host theme/dimension changes must not require a reload.

## Failure and rollback

Input failures stop before upstream fetch. Upstream failures return a bounded typed result and plain text. UI failures fall back to text and links. Host incompatibility holds that adapter without changing the public MCP tool semantics.

Before deployment, capture the dry-run bundle, package lock hash, config, tested route matrix, intended Worker/domain, and previous deployed version. After deployment, verify the exact public routes and one negative private/unknown case. Roll back to the recorded previous Worker version if the MCP handshake, UI resource, public source boundary, or error rate fails its gate.

## Maintenance cadence

Recheck Cloudflare/MCP documentation and package compatibility at every dependency update. Re-run all protocol and security tests when the MCP SDK generation, Agents version, OpenAI adapter, resource MIME/metadata, allowed origins, component registry, or action set changes. Keep old fixtures until all supported hosts have migrated.
