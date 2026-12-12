# Guth assurance preflight contract v0.1

Status: `FOUNDER-DIRECTED SKILL CANDIDATE / PROCEDURAL CONTROL / NOT PRODUCT CANON / NO EFFECT AUTHORITY`

## Risk and evidence matrix

| Tier | Typical work | Minimum recall | External research | Independent challenge | Effect gate |
|---|---|---|---|---|---|
| R0 | conversation, creative exploration | current turn | only for material unstable claims | no | none unless an effect appears |
| R1 | reversible internal task | current state and relevant source | when claim is unstable | optional | verify target and result |
| R2 | architecture, security, customer, financial, public, database, memory | current raw, adopted law, relevant history, contradictions | current primary sources | required before freeze when practical | exact scope, cost, recovery, approval, receipt |
| R3 | identity, credentials, production, deletion, irreversible, legal/regulatory/health, high-impact security | complete relevant raw window and frozen source set | authoritative current sources | required; escalate expertise where applicable | backup, restore proof, exact approval, rollback/stop, receipt |

## Provisional response contract

For a long R2/R3 task, an early commentary response may contain:

```text
Interpreted objective: <one sentence>
Effect boundary: <what will and will not be changed>
Questions: <one to three material questions>
Safe work continuing: <short list>
```

Questions are non-blocking unless their answer materially changes authority, target, cost, privacy, identity, or irreversibility. Never invent an answer to a blocking question.

## Source binding

For internal evidence, retain when available:

```json
{
  "source_kind": "raw_row | task_turn | file | test | provider_record",
  "source_table": null,
  "source_id": null,
  "timestamp": null,
  "raw_agent": null,
  "namespace": null,
  "similarity": null,
  "locator": "exact stable locator",
  "sha256": "exact content or artifact hash",
  "eligibility": "ELIGIBLE | QUARANTINED | WITHDRAWN | MISSING",
  "claim_state": "OBSERVED | SOURCE-ASSERTED | INFERRED | PROPOSED | UNVERIFIED | CONTRADICTED | UNAVAILABLE"
}
```

Semantic similarity is a discovery property. Cite the underlying raw source.

## Claim review

For every consequential claim, record:

- exact claim;
- claim state;
- source support and freshness;
- contradiction or missing evidence;
- consequence if wrong;
- verification or hold action.

Do not let a large citation count substitute for source quality. Do not call model agreement consensus, independent assurance, or certification.

## Cross-model critique receipt

Record:

```json
{
  "purpose": "critique",
  "provider": "exact provider",
  "model": "exact model/version",
  "prompt_sha256": "...",
  "input_manifest_sha256": "...",
  "output_sha256": "...",
  "input_tokens": 0,
  "output_tokens": 0,
  "cost_usd": 0.0,
  "latency_ms": 0,
  "source_access": "frozen bounded manifest",
  "authority": "NONE",
  "disposition": "UNREVIEWED | ACCEPTED_AS_CRITIQUE | REJECTED | PARTIAL"
}
```

Never provide hidden credentials, unrelated transcripts, private third-party data, or cross-tenant content to a critique route. A preferred Sonnet route is still subject to availability, data policy, cost approval, and role-specific qualification.

## Structured brainstorm panel

Every structured R2/R3 brainstorm and explicit founder brainstorm follows `BRAINSTORM_PANEL_CONTRACT.md`. The intended panel is three role-separated Sonnet passes, two role-separated GPT subagent passes, and the assigned agent as conductor. A complete provider route, transcript receipt, privacy boundary, and cost ceiling are prerequisites, not cleanup work after dispatch.

If a prerequisite is missing, record `PANEL_HELD` and use only a labeled local provisional comparison. Panel output remains critique evidence with `authority: NONE`; agreement does not establish consensus, independence, truth, adoption, or permission.

## Effect receipt

An R2/R3 effect receipt should name the founder instruction, operator, target, before-state hash, action, result, after-state hash, verification, recovery path, cost, external side effects, and unresolved boundary. A receipt proves only the named event.

## Failure behavior

Hold the effect when:

- the exact target or authority is unresolved;
- source evidence is missing or contaminated;
- a current authoritative source is required but unavailable;
- backup or restore proof is required and absent;
- cross-tenant or cross-agent isolation is unproven;
- a credential, identity, production, or destructive boundary lacks exact approval;
- a material model or configuration change has not been requalified.

Continue safe read-only analysis and report the exact boundary.
