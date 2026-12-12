# Generative UI decision

Reviewed 2026-09-11 by Stan. Workers researched Cloudflare, OpenAI and Claude/Apple independently on Sol/Sol/Terra; the lead checked the contracts against actual public sources and corrected proposed IDs/URLs/revision fields to match the current site.

Use a trusted component catalog with a strict data schema. json-render explicitly separates a catalog's allowed outputs from platform registry implementations and named action handlers ([official registry documentation](https://json-render.dev/docs/registry)). A2UI describes a declarative protocol whose clients render native widgets ([official introduction](https://a2ui.org/introduction/what-is-a2ui/)). They are relevant options for a broader Guth component ecosystem; this release does not install them or claim protocol compatibility.

MCP Apps solves a different integration step: a supported chat host displays reviewed HTML and brokers tool calls. A Guth page in an embedded browser and an MCP App may share the same bundle/data, but neither automatically inherits the other host's tools, account cookies or Apple entitlements. SwiftUI/App Intents need native adapters. Tim's current snippets/full-sheet interaction is a useful UX precedent; no portable native snippet contract was recovered within the reviewed inventory.

The implemented first slice is a fixed Library explorer and editable agent draft backed by a typed source result. Its component/schema files are a starting catalog. Model-composed arbitrary layouts and full native parity remain separate implementation/qualification work. Do not describe this first view as a completed general UI generation engine.

Current website readback: https://guthlabs.ai/docs/field-guides/ resolves anonymously with 25 candidate guide overview links. Full overview text is retrieved only after live membership verification. Search hashes identify the observed catalog HTML; fetch hashes identify extracted page main text. These are content observations, not historical immutable backend revision IDs or publication timestamps.

Private integration: canonical OAuth discovery currently returns404. The public Worker has no database binding, account token, private filesystem catalog or notebook writer. The existing local Guth plugin retains its separately configured private runtime. Hosted private consent, client grants, JWT resource validation and tenant isolation tests remain required before exposing private operations.

Instruction drift: concise packaged skills improve activation and workflow, but do not force obedience. The concrete server boundaries in this release are fixed public origin, live allowlist membership, strict tool/input registry, bounded payloads, no code execution, no private tools, current source status/hash and explicit draft-only output. The lead reviews delegated changes and negative tests. A skill snapshot or approved directory listing does not establish persistent memory, fleet adoption or perfect compliance.
