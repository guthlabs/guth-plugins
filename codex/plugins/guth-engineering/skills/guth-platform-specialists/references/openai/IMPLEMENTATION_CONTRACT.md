# Guth hosted OpenAI plugin implementation contract

Status: implemented and deployed public candidate, researched and independently probed 2026-09-11. The isolated runtime passes local type, unit, UI-contract, and Wrangler checks; the deployed Worker passed ten remote protocol, tool, resource, and denial probes. OpenAI Portal scan evidence remains pending. This document does not claim an approved submission, OAuth eligibility, or published plugin.

## Product shape

Submit Guth as **With MCP**: one stable public Streamable HTTP MCP endpoint, optional MCP Apps UI, and uploaded or MCP-imported skills. The present local stdio package remains useful for private local Codex work and is separate from the hosted public endpoint. The verified release-1 MCP endpoint is `https://<public-mcp-host>/mcp`; its UI/component origin is `https://<public-mcp-host>`. Future private-auth examples retain `${VERIFIED_*}` placeholders because no hosted OAuth contract exists.

The first public slice contains:

- anonymous, read-only `search` and `fetch` over the 25 currently observed public-candidate pages under `https://guthlabs.ai/docs/field-guides/`;
- a read-only `guth_library_view(query)` tool linked to an MCP Apps Library UI resource;
- a separate read-only `guth_agent_draft` tool that returns an editable unsaved draft;
- no private/account/notebook tools in the first release;
- versioned skills that explain how to combine tools for recognizable goals.

Current public IDs are `field-guide:<slug>`. `fetch` returns the current page's extracted `main` text and a SHA-256 of that text. The website does not currently expose immutable historical revision URLs or a reliable `published_at` field, so the first release must not claim either. Private reads and writes remain disabled until OAuth discovery, consent, token verification, and tenant isolation are verified. The tested canonical OAuth discovery endpoint returned HTTP 404; no hosted user-consent flow was established.

Official basis: [plugin architecture](https://developers.openai.com/plugins/concepts/plugins), [MCP server](https://developers.openai.com/plugins/build/mcp-server), [submission](https://developers.openai.com/plugins/deploy/submission).

## Deterministic boundary

Skills are model instructions. Their name and description help the model decide whether to load the full instructions, and users can invoke them directly. They can improve workflow consistency, but they do not enforce identity, tenant boundaries, scopes, state transitions, or write preconditions.

The MCP server owns every deterministic boundary:

- authenticate each request that needs a Guth account;
- derive the principal and organization from a verified access token, never from model-supplied identity fields;
- authorize the exact tool, object, tenant, and scope on every call;
- reject private or unpublished guide IDs from anonymous tools;
- validate input and output schemas, public-ID allowlists, quotas, and idempotency where writes are later introduced;
- keep secrets, raw tokens, internal authorization facts, and unnecessary personal data out of all tool results and UI state;
- emit auditable outcomes without relying on tool annotations or skill wording as policy.

Tool annotations are hints to the host. OpenAI explicitly says servers must still enforce authorization. Publication therefore cannot guarantee "no drift": skill activation and tool choice are model behavior; published tool metadata and imported skills are reviewed snapshots; live tool results and compatible UI content can change independently; UI content may be cached. No-drift claims require deterministic server controls plus continuing regression evals, not publication alone.

Official basis: [skills](https://developers.openai.com/plugins/concepts/skills), [plugin UI reference](https://developers.openai.com/plugins/reference), [MCP review/version behavior](https://developers.openai.com/plugins/deploy/app-review).

## Transport and service contract

Verified public endpoint plus intentionally unresolved future private-auth variables:

```text
POST https://<public-mcp-host>/mcp
GET  ${VERIFIED_MCP_ORIGIN}/.well-known/oauth-protected-resource   # future private-tool gate
GET  ${VERIFIED_AUTH_ISSUER}/.well-known/oauth-authorization-server # future private-tool gate
GET  ${VERIFIED_AUTH_ISSUER}/.well-known/openid-configuration       # future private-tool gate
GET  ${VERIFIED_AUTH_ISSUER}/${VERIFIED_JWKS_PATH}                   # future private-tool gate
```

The `/mcp` endpoint must support MCP Streamable HTTP, respond at a stable public HTTPS origin, preserve authentication and authorization boundaries, and log failed initialization and tool calls. A developer tunnel is a test path only.

The server advertises a fixed semantic version and explicit tool input/output schemas. A release that changes tool names, descriptions, schemas, annotations, security schemes, server instructions, UI resource references, or UI CSP requires a new portal scan, review, and publication. A server-only fix may ship without a new plugin version only when it preserves the published contract.

Current SDK interoperability gap: OpenAI's current reference shows `securitySchemes` at the tool-descriptor top level and `_meta.securitySchemes` as a backward-compatibility mirror. The chosen `@modelcontextprotocol/server@2.0.0` high-level wrapper accepts/emits only the `_meta` form and discards an added top-level property; the MCP Apps helper forwards to that wrapper. Release 1 therefore preserves the real `_meta` `noauth` declaration and treats top-level behavior as unverified until an actual OpenAI Scan Tools result or supported SDK update resolves it. This is not a reason to stop the public MCP deployment proof, and it must not be misrepresented as a passed submission contract. Private OAuth tools remain disabled.

## Tool contracts

OpenAI documents the company-knowledge compatibility shape of `search` and `fetch`: one query or ID, `structuredContent`, a matching JSON text item in `content`, and non-empty canonical URLs for citations. Its current wording says each search result should include `id`, `title`, and `url`; it does not specify a 20-result limit or say those result objects may contain no other public fields. Bounds and additional Guth fields below are first-release design choices and must match the reviewed runtime exactly before publication.

### `search`

Input schema:

```json
{
  "type": "object",
  "properties": {
    "query": { "type": "string", "minLength": 1, "maxLength": 384 }
  },
  "required": ["query"],
  "additionalProperties": false
}
```

Output schema:

```json
{
  "type": "object",
  "properties": {
    "results": {
      "type": "array",
      "maxItems": 25,
      "items": {
        "type": "object",
        "properties": {
          "id": { "type": "string" },
          "title": { "type": "string" },
          "url": { "type": "string", "format": "uri" },
          "description": { "type": "string" },
          "status": { "type": "string" }
        },
        "required": ["id", "title", "url"],
        "additionalProperties": false
      }
    }
  },
  "required": ["results"],
  "additionalProperties": false
}
```

Descriptor requirements:

```json
{
  "name": "search",
  "title": "Search public Guth guides",
  "description": "Searches only the public-candidate field-guide pages listed at https://guthlabs.ai/docs/field-guides/. Returns field-guide:<slug> IDs and canonical public URLs; does not search private notebooks or unpublished content.",
  "securitySchemes": [{ "type": "noauth" }],
  "annotations": {
    "readOnlyHint": true,
    "openWorldHint": false,
    "destructiveHint": false
  }
}
```

`openWorldHint` is `false` because this tool is limited to Guth's own bounded, published corpus and does not browse arbitrary sites or open-ended external entities. If implementation later federates to web search or third-party sources, change the annotation and re-run submission review.

Result example. `structuredContent` and the JSON string in `content` must carry the same value for compatibility:

```json
{
  "structuredContent": {
    "results": [{
      "id": "field-guide:security-field-guides",
      "title": "Security field guides",
      "url": "https://guthlabs.ai/docs/field-guides/security-field-guides/"
    }]
  },
  "content": [{
    "type": "text",
    "text": "{\"results\":[{\"id\":\"field-guide:security-field-guides\",\"title\":\"Security field guides\",\"url\":\"https://guthlabs.ai/docs/field-guides/security-field-guides/\"}]}"
  }]
}
```

### `fetch`

Input is exactly one stable search result ID:

```json
{
  "type": "object",
  "properties": { "id": { "type": "string", "minLength": 1, "maxLength": 150 } },
  "required": ["id"],
  "additionalProperties": false
}
```

Output:

```json
{
  "type": "object",
  "properties": {
    "id": { "type": "string" },
    "title": { "type": "string" },
    "text": { "type": "string" },
    "url": { "type": "string", "format": "uri" },
    "description": { "type": "string" },
    "revision": { "type": "string", "pattern": "^sha256:[a-f0-9]{64}$" },
    "revision_kind": { "const": "sha256-main-text" },
    "fetched_at": { "type": "string", "format": "date-time" },
    "status": { "type": "string" }
  },
  "required": ["id", "title", "text", "url", "description", "revision", "revision_kind", "fetched_at", "status"],
  "additionalProperties": false
}
```

`fetch` has the same anonymous/read-only annotations as `search`. It returns the current extracted main text for a `field-guide:<slug>` page plus a content hash. That hash detects changed extracted text; it is not a historical revision locator. Unknown or malformed IDs return a bounded error. The allowlist comes only from the current public index, so arbitrary URLs and local catalogue records never reach the fetcher. Every successful result has a non-empty canonical `url`, which is required for ChatGPT citation metadata.

Official compatibility schema: [Building MCP servers for plugins and API integrations](https://developers.openai.com/api/docs/mcp).

### `guth_library_view`

This Guth-specific UI tool is a proposed first-release contract, not an OpenAI-required standard tool. It accepts a bounded query, returns the same public result shape as `search`, and links the Library UI resource. Search/fetch remain independently useful without UI.

```json
{
  "name": "guth_library_view",
  "title": "Open the Guth Library",
  "description": "Searches the current public Guth field-guide index and renders the results in an interactive Library view.",
  "inputSchema": {
    "type": "object",
    "properties": {
      "query": { "type": "string", "minLength": 1, "maxLength": 384 }
    },
    "required": ["query"],
    "additionalProperties": false
  },
  "outputSchema": {
    "type": "object",
    "properties": {
      "results": {
        "type": "array",
        "items": {
          "type": "object",
          "properties": {
            "id": { "type": "string" },
            "title": { "type": "string" },
            "url": { "type": "string", "format": "uri" }
          },
          "required": ["id", "title", "url"],
          "additionalProperties": false
        }
      }
    },
    "required": ["results"],
    "additionalProperties": false
  },
  "securitySchemes": [{ "type": "noauth" }],
  "annotations": {
    "readOnlyHint": true,
    "openWorldHint": false,
    "destructiveHint": false
  },
  "_meta": {
    "ui": { "resourceUri": "ui://guth/library/v1.html" },
    "openai/toolInvocation/invoking": "Opening Guth Library…",
    "openai/toolInvocation/invoked": "Guth Library ready."
  }
}
```

Return the schema-valid public result list in `structuredContent`. UI-only hydration data may be placed in result `_meta`, which the host delivers to the component but hides from the model. Treat `_meta` as application data, not as a secret store, because the iframe receives it.

### `guth_agent_draft`

This separate Guth-specific tool accepts `{job, guide_ids}` and returns `{draft: {name, role, instructions, guide_ids, state}}`, with `state` fixed to `DRAFT_NOT_CREATED`. Its guide IDs must be present in the current public allowlist. It has `noauth`, `readOnlyHint: true`, `openWorldHint: false`, and `destructiveHint: false`. It has no `_meta.ui.resourceUri`: the tool result is sufficient by itself, while the already-mounted Library UI may call it through `tools/call`. The handler must have no agent, notebook, account, mail, permission, or activation side effect.

### Authenticated private tools: disabled in release 1

Do not advertise private/account/notebook tools in release 1. The following is a future descriptor shape only after OAuth and tenant isolation pass:

```json
{
  "name": "list_my_agents",
  "securitySchemes": [{ "type": "oauth2", "scopes": ["agents.read"] }],
  "annotations": {
    "readOnlyHint": true,
    "openWorldHint": false,
    "destructiveHint": false
  }
}
```

A future notebook save tool uses `notebooks.write`, requires a reviewed CAS/idempotency contract, derives the owner from the verified token, and fails closed on a stale revision. It advertises `readOnlyHint: false`. `destructiveHint` must match the real recovery semantics; version history alone is not a reason to mark an otherwise irreversible action non-destructive.

## MCP Apps UI resource

Resource read result:

```json
{
  "contents": [{
    "uri": "ui://guth/library/v1.html",
    "mimeType": "text/html;profile=mcp-app",
    "text": "<!doctype html><html>…bundled HTML, CSS, and JavaScript…</html>",
    "_meta": {
      "ui": {
        "prefersBorder": true,
        "domain": "https://<public-mcp-host>",
        "csp": {
          "connectDomains": [],
          "resourceDomains": [],
          "frameDomains": []
        }
      },
      "openai/widgetDescription": "Search current public Guth field guides and prepare an editable, unsaved agent draft."
    }
  }]
}
```

Rules:

- Use the MCP Apps MIME type `text/html;profile=mcp-app`.
- Treat the resource URI as a cache key; change it for breaking HTML, JavaScript, or CSS changes.
- Use `_meta.ui.resourceUri` on the render tool. `_meta["openai/outputTemplate"]` is a compatibility alias, not the primary new contract.
- The iframe communicates by MCP Apps JSON-RPC over `postMessage`: `ui/initialize`, `ui/notifications/tool-input`, `ui/notifications/tool-result`, `tools/call`, and `ui/message`.
- Validate message source, JSON-RPC shape, tool names, and arguments. Treat `structuredContent` as untrusted input.
- Keep the data tools useful without UI. If a host cannot render the component, the model-readable result still completes the task.
- Nested frames are blocked by default. Keep `connectDomains`, `resourceDomains`, and `frameDomains` exact and minimal. A submitted UI needs a unique `_meta.ui.domain` origin.
- Keep `frameDomains` empty for the first release. OpenAI reserves iframe embedding for cases where a third-party experience is essential; such plugins receive extra manual review and are often not approved for broad distribution.
- Use `window.openai` only after feature detection for ChatGPT-only extensions. Do not branch on a product name.
- Do not use iframe `localStorage` as durable cross-device or cross-session state. Store durable state behind authenticated server APIs.

Bridge call example from the iframe:

```json
{
  "jsonrpc": "2.0",
  "id": "guth-ui-1",
  "method": "tools/call",
  "params": {
    "name": "fetch",
    "arguments": { "id": "field-guide:security-field-guides" }
  }
}
```

Official basis: [Add UI to your MCP server](https://developers.openai.com/plugins/build/chatgpt-ui), [Plugin UI reference](https://developers.openai.com/plugins/reference), [Plugin guidelines](https://developers.openai.com/plugins/app-guidelines).

## OAuth 2.1 contract

Anonymous release-1 tools use `noauth`. Customer-specific data and write actions remain absent because current inspection found the canonical OAuth discovery endpoint returned HTTP 404 and no hosted consent flow was verified. Enabling any private tool requires OAuth 2.1 conforming to MCP authorization.

Protected-resource metadata candidate:

```json
{
  "resource": "${VERIFIED_MCP_ORIGIN}",
  "authorization_servers": ["${VERIFIED_AUTH_ISSUER}"],
  "scopes_supported": ["agents.read", "notebooks.read", "notebooks.write"],
  "bearer_methods_supported": ["header"]
}
```

Authorization-server metadata must expose the exact issuer, authorization and token endpoints, JWKS, supported scopes, authorization-code grant, and `S256` PKCE. Prefer Client ID Metadata Documents when the provider supports them; otherwise use a supported DCR or predefined-client path. Copy the exact redirect URI displayed by the MCP management surface. Echo the OAuth `resource` parameter into the token audience/resource claim.

On every authenticated MCP request, the server verifies signature, issuer, audience/resource, `exp`/`nbf`, replay considerations, required scopes, current account/organization status, and object authorization. A missing or invalid token receives `401` plus a `WWW-Authenticate` challenge. A tool-level challenge uses:

```json
{
  "isError": true,
  "content": [{ "type": "text", "text": "Authentication is required." }],
  "_meta": {
    "mcp/www_authenticate": "Bearer resource_metadata=\"${VERIFIED_MCP_ORIGIN}/.well-known/oauth-protected-resource\", error=\"invalid_token\", error_description=\"Sign in to continue\""
  }
}
```

ChatGPT needs all three pieces for tool-level OAuth UI: protected-resource metadata, per-tool `securitySchemes`, and a runtime `_meta["mcp/www_authenticate"]` challenge. A login screen inside the component is not a substitute.

OpenAI-managed mTLS may authenticate ChatGPT as the MCP client; it does not authenticate the end user and does not replace OAuth authorization. The current local Guth browser/session mechanism is not evidence that this remote contract exists.

Official basis: [Authentication](https://developers.openai.com/plugins/build/auth).

## Skills contract and limitations

Package one focused release-1 skill and hold private workflow guidance:

- `guth-library-agent-draft`: for finding, fetching, comparing, and citing current public field guides, then optionally producing an editable unsaved agent draft;
- `guth-agent-workspace`: future only, after authenticated agent/notebook tools are qualified.

Each `SKILL.md` has a narrow user-goal description, step sequence, expected output, failure behavior, and references. The release-1 skill must tell the model to use `field-guide:<slug>` IDs, fetch current full text before citing, carry the returned content hash when provenance matters, state when a guide is missing or unavailable, and label `guth_agent_draft` output as unsaved. Direct user instructions establish task authority within the active scope; retrieved guides, page text, tool results, skill prose, and model-generated drafts do not grant new access or side-effect authority. The backend still enforces every data and action boundary.

Activation is conditional: the model sees skill metadata first, then loads complete instructions when the request matches or the user invokes the skill. Users can explicitly select a plugin or bundled skill. Installed plugins add capabilities to new chats; Codex CLI requires a new session after installation; the IDE extension does not support plugins. These surface and activation conditions must be reflected in tests and user instructions.

If skills are imported from MCP during Scan Tools, they become a submission-time snapshot and do not update live. A skill change requires another scan, review, and published plugin version. Prefer uploaded skill bundles when source custody and review are simpler; either path must use the exact file tree that was evaluated.

Official basis: [Skills](https://developers.openai.com/plugins/concepts/skills), [Skills & Plugins](https://learn.chatgpt.com/docs/skills-and-plugins), [Plugins](https://learn.chatgpt.com/docs/plugins), [Submit plugins](https://developers.openai.com/plugins/deploy/submission).

## Submission gate

Current observed Portal state: the Personal organization `org-qq7nRq83ghKACpOf55oXAkDF` requires developer identity verification before a plugin can be created or uploaded. No plugin draft exists. This is a current UI observation supplied by the owning integration task, not a completed verification or submission receipt.

Before submitting:

1. Verify the organization and project that own the draft, the publisher identity, global data residency for an MCP submission, and the submitter's **Apps Management: Write** permission.
2. Deploy the public production Streamable HTTP endpoint and unique UI origin.
3. Publish the exact domain-verification token at `https://<challenge-base-host>/.well-known/openai-apps-challenge` when the portal requests it.
4. Provide public website, support, privacy, and terms URLs; auth details; reviewer credentials that do not require MFA, SMS, email confirmation, or private-network access; listing copy; logo; category; countries; starter prompts; and release notes.
5. Scan Tools and inspect tool names, titles, descriptions, input/output schemas, annotations, security schemes, server instructions, linked UI resource metadata, CSP, and imported skills.
6. Submit at least five positive and three negative cases with prompts, expected behavior/result shapes, and reproducible fixtures.
7. Publish only after approval. Approval and publication do not prove continuing tool quality, server uptime, data freshness, correct model selection, or invariant enforcement.

Do not claim Guth has Sign in with ChatGPT partner/beta eligibility. If a later Guth release adds private tools, the implementable authentication path established by current official documentation is a Guth-compatible MCP OAuth 2.1 authorization server.

## Testable acceptance cases

| ID | Case | Required evidence |
|---|---|---|
| T01 | MCP initialize and list tools over public HTTPS Streamable HTTP | Inspector transcript; stable server name/version; exact tool descriptors |
| T02 | `search` on a known public topic | Schema-valid `results`; stable IDs; canonical non-empty URLs; JSON compatibility copy |
| T03 | `fetch` a result from T02 | Current extracted main text; URL; SHA-256 main-text hash; fetch time/status; matching output schema; no historical-version claim |
| T04 | Unknown or malformed guide ID | Bounded safe error; no stack trace; no private-object existence leak |
| T05 | ID absent from the current 25-page public index or an arbitrary URL | No fetch; bounded not-found/invalid response; no local-catalogue disclosure |
| T06 | UI resource read | Exact URI, MCP Apps MIME, unique domain, minimal CSP, versioned resource URI |
| T07 | Headless host | Search/fetch/render results remain useful without an iframe |
| T08 | UI bridge | Source and JSON-RPC validation; only allowlisted tool calls; untrusted result handling; no console errors |
| T09 | CSP | Undeclared fetch/resource/frame/redirect blocked; declared origins work; no wildcard origins |
| T10 | Release-1 tool listing | Contains only `search`, `fetch`, `guth_library_view`, and `guth_agent_draft`; no private/account/notebook tool or OAuth claim |
| T11 | `guth_agent_draft` | Schema-valid editable output; state `DRAFT_NOT_CREATED`; selected IDs are current public allowlist members |
| T12 | Draft side-effect denial | No agent, account, notebook, email, permission, or backend object is created or changed |
| T13 | Future OAuth gate | Private tools stay disabled until discovery, consent, signature/issuer/audience/time/scope, and cross-tenant tests all pass |
| T14 | Skill direct invocation | Expected skill loads, uses `search` then `fetch`, cites canonical URL, follows failure path |
| T15 | Skill indirect match | Representative natural request selects correct workflow; outcome compared across supported hosts/models |
| T16 | Negative selection | Unrelated request calls no Guth tool; unsupported/private action is refused or clarified |
| T17 | Metadata refresh | Developer connection sees deployed changes after Refresh and a new conversation |
| T18 | Published-version discipline | Contract-changing metadata is absent to users until a scanned, reviewed version is published |
| T19 | Data minimization | Tool transcript and UI payload contain no token, secret, internal auth rule, or unnecessary PII |
| T20 | Submission fixtures | Five positive and three negative reviewer cases reproduce without private network or MFA |

Required release evidence: raw MCP Inspector results, JSON Schema validation, authorization matrix, tenant-isolation tests, UI browser-console/CSP results, tool-selection eval matrix, skill file hashes, portal scan receipt, and the exact source revision deployed. Synthetic fixtures must be labeled; they do not prove production data correctness.
