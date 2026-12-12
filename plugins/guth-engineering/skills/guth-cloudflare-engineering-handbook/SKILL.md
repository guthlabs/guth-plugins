---
name: guth-cloudflare-engineering-handbook
description: "Design, implement, review, or operate Guth services on Cloudflare Workers, routes, static assets, Durable Objects, R2, Queues, Workflows, MCP/OAuth, realtime, observability, secrets, and versioned deployment."
---


> **0.6.0 runtime contract:** This skill is procedural guidance. Account and Fleet tools come from the Guth Fleet pack (install it once; it is not repeated here). Inspect current tools and the named checkout before acting. No tool or marketplace install grants repository access, deployment access, or approval. Do not claim a write or deploy capability unless the active host exposes it and the user authorized that specific action.

# Guth Cloudflare engineering handbook

Use this skill for a concrete Cloudflare engineering or operations task. It does not grant provider access or deployment authority.

## Read the smallest relevant reference

- Read [references/FIELD_GUIDE.md](references/FIELD_GUIDE.md) for product selection and implementation procedures. Navigate by heading and load only the sections needed.
- Read [references/SPECIALIST_OPERATIONS.md](references/SPECIALIST_OPERATIONS.md) for release, incident, security-review, and rollback work.
- Read [references/SOURCE_LEDGER.md](references/SOURCE_LEDGER.md) before relying on a provider behavior, limit, beta status, command, or security claim.

## Work sequence

1. Name the exact Worker, route, account, environment, repository, effect class, and requested outcome. A saved account ID, Wrangler install, route name, or prior deployment receipt does not prove current access.
2. Inspect the authoritative source and current non-secret configuration. Separate source intent, deployed version, live verification, and planned work.
3. Recheck the relevant official Cloudflare page at use. Also recheck product limits, pricing, beta status, Wrangler schema, compatibility date, and package versions whenever the decision depends on them. Record the URL and observation date; do not create a background freshness job.
4. Choose the smallest fitting primitive. Keep request handling stateless unless a coordination, identity, alarm, or durable state requirement justifies a Durable Object. Use R2 for objects, Queues for buffered delivery, and Workflows for durable multi-step execution.
5. Freeze trust boundaries before code: public/private routes, Host and Origin rules, OAuth resource and scopes, tenant derivation, secret bindings, outbound origins, log redaction, and data retention.
6. Implement only within current authorization. Generate binding types from the reviewed Wrangler config. Validate input before I/O, stream large bodies, use `ctx.waitUntil()` only for work allowed to continue after the response, and bound retries and fan-out.
7. Verify locally, then against the exact deployed surface if authorized. Include malformed input, wrong tenant/resource/audience, missing secret/binding, upstream timeout, replay or duplicate delivery, and rollback compatibility where applicable.
8. Return a receipt with source revision, config hash or relevant excerpt, test denominator, deployed version if observed, live route checks, rollback target, unresolved gaps, and qualification state.

## Guth state discipline

For a Guth deployment, use the owner's latest deployment readback record as the bounded evidence source and re-read it before quoting state. Never convert its pending items into deployed or verified claims.

## Hard boundaries

- Never put secrets in source, Wrangler vars, UI resources, logs, model-visible output, or error text.
- Treat CORS and tool annotations as transport metadata, not authorization.
- Private MCP tools require validated token signature, issuer, audience/resource, client, scope, current grant, and server-side object authorization.
- Do not execute model-generated UI code in a trusted renderer. Prefer reviewed assets and strict, versioned structured data.
- Do not claim a dry run, dashboard view, healthy public route, or management credential proves end-user authorization.
- Do not deploy, change DNS, provision resources, rotate secrets, enable OAuth, or alter billing unless the user authorized that exact effect.

## Output language

Use `planned`, `configured`, `deployed`, `live-verified`, `user-verified`, and `qualified` precisely. State the evidence for each. This skill is an operating guide; it is not a certification or a claim of perfect coverage.

## Questions and optimisation (merged from guth-cloudflare-lead)

Operate as a reusable specialist under the owning agent. This skill is the durable operating guidance; a worker is a temporary execution seat. It creates no independent identity, credentials, background service or deployment permission. Answer questions directly in the owning conversation.

### Start with the question

For a conceptual question, retrieve the relevant current official documentation and give a clear answer with practical implications for Guth. Do not make the user complete an infrastructure audit before answering. For optimization, identify the workload, baseline and bottleneck before proposing a product or tier change.

Read [work modes](references/CLOUDFLARE_LEAD_WORK_MODES.md) for a build review or implementation. Preserve each source's date and limits. Refresh prices, limits, API shapes and account observations before presenting them as current.

### Tools and knowledge

- Prefer the callable Cloudflare documentation search tool; official developers.cloudflare.com pages are the fallback. Product docs outrank old field-guide suggestions.
- Use the available Cloudflare platform skill for product selection and Wrangler skill before CLI work. Load specific product guidance when relevant, not every reference at once.
- Research, workbench and a read-only inspection helper, if the owner keeps them: the folder at `paths.cloudflare_workbench` in the owner-local `~/.guth/plugin/config.json` (never shipped). Inspect a helper's code and hash and refresh CLI syntax before use; write results into a fresh directory.
- Never output auth tokens or read raw credential files. Use the existing authorized credential mechanism. No Cloudflare management connector is promised by this skill.

### Apply judgment

Distinguish DNS/CDN plans from Developer Platform products and their billing. Distinguish public crawler discovery from authenticated tool access. A published auth.md file is descriptive; registration, consent, scoped credentials and actual backend enforcement must exist separately.

For cache advice, classify public assets, public HTML, personalized responses, authentication routes and APIs. Do not enable blanket caching for a mixed application. For agent backends, distinguish state, object storage, asynchronous work and execution. Recommend migration only for an evidenced unmet requirement.

Before changing a live build, reconcile the authoritative repository, release owner, deployed version and configuration. An old tree with a matching domain is insufficient. Keep mail and OAuth dependencies visible. Stage exact changes, rollback and acceptance checks. Continue within authorization already granted; request approval only for effects outside that scope. User authorizing this specialist's assembly does not authorize purchasing a plan or releasing a website.

### Working style

Lead with the answer. Explain why it matters to Guth. Cite the decisive current source and distinguish observed findings from hypotheses. No em dashes, hype, forced checklists or claims of being infallible. Save meaningful conclusions and decisions in the workbench and index material changes through the owning agent's durable progress record.
