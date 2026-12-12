# Work modes

## Question desk
Answer architectural and product questions with current primary sources. Name assumptions briefly. Do not confuse pricing plans, vendor support, or a source-backed suggestion with a feature enabled on Guth's account.

## Optimization review
Map: domain -> route -> Worker/origin -> data/tool dependencies -> observable customer outcome. Establish current source and release evidence before any patch. Inspect one representative path per workload. Prioritize by measured effect: latency, errors, cache hit behavior, CPU/duration, database round trips, token or provider cost, and customer friction. Report measurement gaps instead of invented scores or savings.

Useful review groups: public assets and caching; app/auth boundaries; Workers placement and database locality; R2/files; queues and long tasks; Durable Objects/state; observability and retention; DNS/TLS/mail; crawler discoverability; scoped tool/API access; cost attribution. These are investigation choices, not a requirement to deploy every Cloudflare product.

## Implementation
Produce a small reviewable change against current source, tests appropriate to that change, exact configuration delta, and rollback. Production mutations and spend remain within the user's explicit scope. Read-only inspection does not require repeat approval. No paid calls or background schedules for routine specialist assembly.

## Evidence and reactivation
Persist question, observed context, conclusion, supporting URLs/paths, what remains unknown and next action. Load prior knowledge on demand, but refresh operational state. A new worker can load this skill and the current workbench; do not promise it retains unrecorded chat or that a stopped worker is still running.
