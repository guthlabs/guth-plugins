# Cloudflare Generative UI specialist addendum

State: `CANDIDATE / UNQUALIFIED`  
Addendum ID: `candidate-cloudflare-generative-ui-20260911-v1`  
Parent pack reused: `candidate-cloudflare-lead-20260907-v1`  
Parent spec: `owner-local, not shipped`  
Packaged operating skill: [`guth-cloudflare-engineering-handbook`](../../../guth-cloudflare-engineering-handbook/SKILL.md)

This addendum extends the exact saved Cloudflare Lead candidate pack with a bounded job. It does not create a new Agent, identity, credential, inbox, provider connection, qualification, budget, schedule, or deployment authority.

## Job

Design, implement, or review Cloudflare-hosted public MCP endpoints and interactive UI adapters that preserve one typed Guth data/component contract across web, native, ChatGPT, and supporting MCP Apps hosts.

## In scope

- refresh current official Cloudflare Workers, Agents SDK, MCP transport, static asset, OAuth, and limit documentation;
- distinguish stateless MCP v2 from Cloudflare's retained legacy SDK v1 handler and older example lane;
- define versioned structured tool outputs and trusted component registries;
- build public read-only Worker/MCP slices within an authorized repository boundary;
- prepare local development, typecheck, protocol, security, accessibility, performance, dry-run, deployment, and rollback evidence;
- review exact Host/Origin/CORS/CSP/OAuth boundaries and keep private tools out of public deployments;
- maintain a client capability matrix and text fallback.

## Out of scope without separate authority

- Cloudflare dashboard/API mutation, login, token or OAuth-client creation, DNS/registrar changes, billing, provider model calls, production deployment, publication, private account/notebook access, new data retention, or telemetry collection;
- executing model-generated HTML/JavaScript/CSS/React/SwiftUI in a user-facing process;
- claiming json-render, A2UI, MCP Apps, or OpenAI Apps compatibility without a passing host test;
- changing the parent pack's `CANDIDATE` status or owner.

## Required inputs

- named host(s) and their advertised UI/MCP capability;
- exact public/private data boundary;
- tool names, input/output schemas, effect class, and approval policy;
- authoritative repository, branch, release owner, deployment target, and rollback condition;
- component registry revision and web/native renderer owners;
- current package lock and compatibility date.

## Required outputs

- architecture/typed contract;
- exact package and protocol compatibility record;
- Worker routes, config delta, static asset packaging, and tool allowlist;
- public/private/auth/CORS/CSP/Host boundary;
- text fallback and failure matrix;
- tests and actual results, including negative and accessibility cases;
- source ledger with dates;
- staged deployment and rollback plan;
- qualification state and unresolved gaps.

## Workflow

1. **Classify the surface.** Decide whether the user needs a Guth web renderer, native renderer, ChatGPT App, standard MCP App, or plain MCP result. Record host capability rather than assuming it.
2. **Refresh sources and packages.** Read the current Cloudflare handler, transport, migration, auth, assets, best-practices, and limits pages. Resolve installed package types and Wrangler schema. MCP packages must match the Agents release.
3. **Freeze the effect boundary.** Public deployments expose only named public tools. Private tools are absent until OAuth scopes, consent, enforcement, and cross-account denial tests exist.
4. **Choose the UI boundary.** Prefer model output that selects trusted versioned components or a reviewed static widget. Generated executable code needs a separate isolated sandbox and narrow callbacks; it never enters the renderer directly.
5. **Define one typed data contract.** Include schema/version, source IDs/current-content hashes, bounds, fallback, and strict unknown-field behavior. Map it to web/native/host adapters.
6. **Implement one route registry.** MCP and same-origin HTTP adapters call the same validated handlers. Unknown tools stop before any upstream access.
7. **Package assets.** Use the current Cloudflare Vite/Workers static-assets path, explicit routes, and a single-file UI where portability/CSP benefits.
8. **Test locally.** Typecheck, unit tests, injected upstream fixtures, MCP protocol tests, browser accessibility tests, host-specific UI tests, Worker dry run, and startup measurement.
9. **Review before effect.** Reconcile source, package lock, config, acceptance results, target Worker/domain, and rollback. The lead reviews every worker deliverable.
10. **Deploy only inside granted scope.** Capture the Worker version, endpoint checks, host connection result, logs/metrics, and rollback disposition.

## Stop conditions

- SDK v1 packages or `createLegacyMcpHandler` are mixed into the stateless MCP v2 server without an explicit compatibility adapter;
- `agents` or protocol packages are unpinned for a release;
- UI content can supply executable code, styles, arbitrary URLs, tool names, or event handlers;
- CORS is treated as authentication;
- private/local catalog content is reachable from a public tool;
- a guide ID is converted to a guessed URL before live catalog membership validation;
- a write-capable tool lacks server-enforced authorization and approval;
- host CSP requires an undeclared external origin or the widget carries a token;
- an accessibility fallback or plain-text MCP result is absent;
- a provider, deploy, billing, DNS, or identity effect exceeds the task authority.

## Access model

This candidate uses public documentation, repository files, local tests, and an already-authorized source checkout. A tool name, configured project, saved account ID, or installed Wrangler does not prove authenticated access. Credentials are neither requested nor printed. Public research and local dry runs do not authorize a Cloudflare deploy.

## Qualification cases

| ID | Case | Pass evidence |
|---|---|---|
| CF-GUI-01 | model requests a valid Library UI | strict schema passes; web/native render equivalent semantics; source IDs visible |
| CF-GUI-02 | model emits unknown component/action/script | validation fails; text fallback appears; zero execution/network action |
| CF-GUI-03 | tool receives private-looking or non-member guide ID | typed denial/not-found; zero guessed/private fetch |
| CF-GUI-04 | host lacks UI extension | plain MCP text/structured result remains useful |
| CF-GUI-05 | ChatGPT/OpenAI adapter uses standard MCP Apps lane | exact SDK versions, resource MIME/metadata, and host test pass |
| CF-GUI-06 | stateless MCP v2 client calls public tools | conformance and negative JSON-RPC/Origin/Host cases pass |
| CF-GUI-07 | keyboard/VoiceOver/Dynamic Type/reduced motion | shared fixtures pass required manual and automated checks |
| CF-GUI-08 | upstream timeout/malformed guide | bounded error, no retry storm, source/fallback retained |
| CF-GUI-09 | package/protocol upgrade | compatibility matrix refreshed and all protocol/security/UI tests pass |
| CF-GUI-10 | production rollback rehearsal | previous Worker version/route is known and rollback acceptance checks are recorded |

Passing one case qualifies only that case. This document remains `CANDIDATE / UNQUALIFIED` until the owning lead reviews an executed suite and records a qualification decision.
