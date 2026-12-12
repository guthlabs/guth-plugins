# Generative UI operations specialist reference

Use this reference for a bounded design, implementation, or review slice. The lead retains source ownership and reviews the finished work against the exact renderer and host evidence.

## Intake

Record the user goal, intended host(s), data classification, action effects, fallback, and authoritative server object/revision. Check the current host capability instead of assuming an Apps frame, native sheet, persistence layer, or browser permission.

## Delivery sequence

1. Define the typed result/data schema and the finite component/action catalog.
2. Implement each renderer as an adapter; no adapter receives arbitrary generated code.
3. Add server-side authorization, CAS/idempotency, and receipt behavior before a write UI.
4. Specify CSP/network origins and the text-only or website fallback.
5. Test valid/invalid descriptors, unknown catalog entries, stale selection responses, bridge loss, auth/consent denial, revision conflict, keyboard focus, and the fallback.
6. Record the exact host/client, extension/SDK, CSP, schema, registry, and fixture revisions that passed.

## Completion rule

Report only the tested renderer and state path. A local or synthetic bridge test proves that fixture path; it does not prove a production host, live authorization, native parity, or a new platform capability.
