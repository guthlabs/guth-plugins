# Guth Take Notes memory and idea-registry contract v0.2

Status: `NONCANONICAL LOCAL PILOT / READ_DRAFT_ONLY`

## Contents

1. Scope and nonclaims
2. Five non-substitutable planes
3. Stable record types
4. Capture contract
5. Append-only ledger
6. Route policy
7. Retrieval contract
8. Projection contract
9. Hot-start budget
10. Privacy and namespace controls
11. Validation invariants
12. Failure behavior

## 1. Scope and nonclaims

Use this contract only for an explicit, bounded local note operation. An explicit operation is either a direct `$guth-take-notes` invocation or one of the literal triggers accepted by `EXPLICIT_TRIGGERS`: `bank this`, `take note`, `remember this`, `this matters`, `new idea`, `decision`, `put this on the calendar`, `put this on the backlog`, `founder correction`, or `correction`. It creates review candidates, typed registry nominations, deterministic projections, and—when useful—a small provisional research card. It does not replace Tilly boot, establish durable memory, amend Guth canon, promote a claim, establish name ownership or availability, schedule work, activate an agent, or authorize an effect.

The pilot uses synthetic fixtures and source-linked local evidence. It makes no production, security, latency, scientific-memory, identity-fidelity, or general-recall claim.

The permanent boundary is:

```text
memory != truth
retrieval != verification
salience != importance
importance != obligation
identity != authority
note != calendar event
candidate != adoption
registry nomination != ownership
registry nomination != product commitment
provisional research != verified fact
research card != founder evidence
```

## 2. Five non-substitutable planes

### Plane 1 — Capture

Preserve the user's verbatim words and append a concise human note. Capture produces candidates only.

Allowed automatic nomination categories:

- `decision_correction`
- `commitment_deadline`
- `project_owner`
- `durable_preference`
- `unresolved_blocker`
- `contradiction`
- `source_receipt_pointer`
- `distinctive_idea`

Explicit invocation may also create `general_note`. `bank this` may project a candidate to `BACKLOG` when the owner explicitly asks for later review; the projection is not a scheduled or assigned task.

### Plane 2 — Exact evidence / black box

Bind every note to an immutable evidence envelope containing:

- source ID and version;
- SHA-256 of the exact source version;
- locator and exact span;
- original event time;
- observed/ingested time;
- verbatim text and its SHA-256;
- tenant, namespace, and sensitivity.

Do not claim capture of hidden reasoning. Preserve only observable or deliberately supplied content.

### Plane 3 — Synthesis / index

Create human notes, knowledge cards, typed registry nominations, typed links, and cue routes as rebuildable derivatives. Derived content never overwrites the evidence envelope.

### Plane 4 — Truth / adoption

Keep these axes independent:

- verification: `UNVERIFIED`, `ATTRIBUTED_ASSERTION`, `VERIFIED`, `CONTRADICTED`, `WITHHELD`;
- adoption: `NOT_ADOPTED`, `PROPOSED`, `ADOPTED`, `SUPERSEDED`, `WITHDRAWN`;
- contradiction: `NONE`, `OPEN`, `ADJUDICATED`;
- source eligibility: `ELIGIBLE`, `QUARANTINED`, `WITHDRAWN`, `MISSING`.

The pilot writes `UNVERIFIED`, `NOT_ADOPTED`, and `NEEDS_REVIEW`. It cannot write `VERIFIED` or `ADOPTED`.

### Plane 5 — Authority / effects

Every pilot record carries:

```json
{
  "authority": "NONE",
  "effect_ceiling": "READ_DRAFT_ONLY"
}
```

No note, cue, confidence, repetition, calendar projection, route count, model output, or receipt changes permission.

## 3. Stable record types

### `EV-` — immutable evidence envelope

Identify exact source/version/hash/locator/span and separate event, observation, and ingestion times.

### `NTE-` — note event

Record the capture trigger, actor, verbatim text, concise note, category, and explicit versus automatic origin.

### `NOTE-` / `IDEA-` — evolving human note

Use `IDEA-` for a distinctive idea and `NOTE-` otherwise. Create version 1 as `NEEDS_REVIEW`; later versions must append rather than replace.

### `KID-` — knowledge card

Provide a concise statement, status axes, evidence IDs, and source chronology. A card is an index object, not proof.

### `RGN-` — typed registry nomination

Classify a literal, evidence-linked term into one of these candidate-only registries:

- `FORD_VISION`
- `NAMESPACE`
- `PRODUCT`
- `STANDARD`
- `EXPERIMENT`
- `PUBLICATION`
- `IP_LEAD`
- `BACKLOG_SPARK`

Every nomination is `NEEDS_REVIEW / UNVERIFIED / NOT_ADOPTED / CANDIDATE_ONLY`. It cannot establish availability, ownership, patentability, priority, product commitment, or authority. The deterministic registry index aggregates evidence without replacing or merging source nominations.

### `LNK-` — typed association

Use a declared type such as:

- `EVIDENCE_FOR`
- `DERIVED_AS`
- `CONTRADICTS`
- `CORRECTS`
- `DEPENDS_ON`
- `PART_OF`
- `RELATES_TO`
- `PROJECTS_TO_BACKLOG`
- `PROJECTS_TO_CALENDAR`
- `CHRONOLOGY_NEIGHBOR`
- `REGISTRY_NOMINATES`

Never infer causation from chronology. One-hop association is retrieval help only.

### `RTE-` — cue route

Map one visible cue to one knowledge card. Multiple routes may target the same card.

Allowed current states:

- `ACTIVE`
- `FADING`
- `TIP`
- `DORMANT`
- `REACTIVATED`

Store original event time separately from transition/reactivation time. `DORMANT` removes the cue from boot projection and never deletes its route, card, note, or evidence.

### `RCP-` — hash-bound receipt

Bind the operation, request fingerprint, source hash, appended record IDs, prior ledger hash, current transaction hash, authority boundary, and result.

## 4. Capture contract

Require these input fields:

```json
{
  "operation": "capture",
  "request_id": "unique-human-stable-id",
  "mode": "explicit",
  "trigger": "take note",
  "actor": "Annabel",
  "tenant_id": "guth-internal",
  "namespace": "tilly-remembrance-pilot",
  "category": "distinctive_idea",
  "note_type": "IDEA",
  "verbatim": "Agent Notetaking should become a cross-fleet term.",
  "short_note": "Agent Notetaking as a cross-fleet term",
  "cues": ["agent notetaking", "cross-fleet term"],
  "source": {
    "source_id": "SRC-DIALOGUE-001",
    "version": "sha256-bound-v1",
    "sha256": "64 lowercase hex characters",
    "locator": "fixture://dialogue/001",
    "span": {"kind": "sequence", "start": 695, "end": 695},
    "event_time": "2026-07-28T02:18:03.873Z",
    "observed_time": "2026-07-28T02:18:03.873Z"
  },
  "sensitivity": "INTERNAL",
  "contains_secret": false,
  "third_party_private": false,
  "generation_anchor": false,
  "projection_target": "NONE",
  "registry_nominations": [
    {
      "registry_type": "FORD_VISION",
      "term": "Agent Notetaking",
      "evidence_quote": "Agent Notetaking",
      "nomination_reason": "Proposed future cross-fleet note practice",
      "nomination_mode": "EXPLICIT_USER",
      "evidence_method": "DIRECT_TEXT"
    }
  ]
}
```

Use `mode: auto` only for the bounded automatic categories. All outputs remain `NEEDS_REVIEW`.

Reject:

- secrets or credential-like text;
- private third-party content;
- missing or malformed source hashes/spans/times;
- cues containing hidden record IDs;
- vague or duplicate requests;
- automatic categories outside the allowlist;
- more than eight cues;
- cues longer than six words or 64 characters;
- requests above the deterministic daily rate limit.
- more than eight registry nominations;
- unknown registry types or nomination modes;
- a registry term whose evidence quote is not literal in the captured verbatim;
- any registry assertion of external availability, ownership, adoption, priority, patentability, or commitment.

Do not preserve rejected secret text in logs or receipts.

## 5. Append-only ledger

Use one JSON object per line in `ledger.jsonl`. Append one transaction containing all records for a logical operation so separate projections cannot become authoritative through a partial multi-file write.

Each transaction binds:

- schema and sequence;
- operation and request ID;
- deterministic deduplication key;
- previous transaction SHA-256;
- record array;
- authority/effect ceiling;
- transaction SHA-256 over canonical JSON excluding the hash field.

Acquire an exclusive local lock before reading the head and appending. Flush and fsync the append before releasing the lock. Reject a reused request ID with changed content.

Separate JSONL views are deterministic projections of this ledger and may be deleted/rebuilt without losing evidence.

## 6. Route policy

Allow only:

```text
ACTIVE -> FADING
FADING -> TIP
TIP -> DORMANT
DORMANT -> REACTIVATED
REACTIVATED -> ACTIVE
REACTIVATED -> FADING
```

Treat a model self-ping as a nomination. Require deterministic policy to append a transition.

Keep original chronology fixed. Reactivation adds a new time and never moves the source event.

Interpret route count as accessibility only. Do not use it as truth confidence, objective importance, founder priority, or obligation.

## 7. Retrieval contract

Use this ordered ladder:

1. literal cue or stable ID;
2. human note or card;
3. typed one-hop links and original chronology neighbors;
4. project/backlog/calendar projection context;
5. lexical or semantic discovery;
6. tenant, namespace, sensitivity, verification, contradiction, withdrawal, and quarantine filters;
7. exact source spans, hashes, and receipts.

Return:

- `RESOLVED`: one eligible evidence route supports the answer;
- `AMBIGUOUS`: two or more materially plausible records remain;
- `WITHHELD`: a candidate exists but policy or evidence state blocks it;
- `NOT_FOUND`: no support survives the ladder.

Do not claim “I remember” from a semantic candidate. Recognition requires exact evidence resolution and a non-conflicted verification state.

## 8. Projection contract

The immutable ledger and deterministic projection scripts do not yet define a research-card schema. Until one is adopted, keep each provisional research card as a source-linked human review projection outside the ledger, name the related `IDEA-` record and receipt, and preserve its `PROVISIONAL_RESEARCH / NEEDS_REVIEW / UNVERIFIED / NOT_ADOPTED / AUTHORITY NONE / NO EFFECT` labels. Never imply that absence from the ledger makes the card authoritative, and never put research synthesis inside the founder's verbatim evidence envelope.

Generate:

- `sources.jsonl`
- `note-events.jsonl`
- `notes.jsonl`
- `cards.jsonl`
- `registry-nominations.jsonl`
- `registry-index.json`
- `registry-index.md`
- `links.jsonl`
- `routes.jsonl`
- `receipts.jsonl`
- `clipboard.md`
- `remembrance-string.txt`
- `closeout.md`
- `hot-start.json`
- `projection-manifest.json`

The visible remembrance string contains cues separated by semicolons and no hidden record IDs. Sort cues by original event time, then stable route order. Omit DORMANT routes.

The registry index groups by registry type and normalized term while preserving every source nomination and evidence route. It is a candidate view only and does not influence the remembrance string or hot-start salience.

`clipboard.md` preserves recent human-readable candidates and exact source routes. `closeout.md` reports unresolved candidates and route state without claiming completion. `hot-start.json` is a bounded projection, not a boot replacement.

## 9. Hot-start budget

Use a maximum of approximately 5,000 tokens:

| Section | Budget |
|---|---:|
| recent tail and closeout | 1,600 |
| active objective, obligations, and laws | 1,100 |
| active cue routes | 1,000 |
| identity and generation anchors | 650 |
| faint old leads | 350 |
| resolver instructions | 300 |

Estimate tokens deterministically as `ceil(UTF-8 character count / 4)` and record the estimate. Do not pad to the budget.

Load only the last one or two generations immediately. Run full historical traversal separately with authority null, frozen sources, bounded cursors, and candidate-only output.

## 10. Privacy and namespace controls

Bind tenant and namespace in every record, link, cache key, projection, and receipt.

Never capture:

- passwords, tokens, API keys, private keys, recovery codes, or credential material;
- bank, card, routing, or account details;
- private third-party content without explicit authority;
- sensitive intent inferred from context rather than directly supplied;
- unrestricted raw data merely because a semantic index can ingest it.

Treat source paths as locators rather than identity. Apply sensitivity filters before returning any candidate.

## 11. Validation invariants

Require:

1. a valid transaction hash chain;
2. unique record and request IDs;
3. prefix/type agreement;
4. valid 64-character SHA-256 source bindings;
5. exact evidence references for every note and card;
6. link and route referential integrity;
7. declared tenant/namespace/sensitivity on every record;
8. `NONE/READ_DRAFT_ONLY` authority on every transaction and record;
9. no secret-pattern match;
10. no hidden IDs in the remembrance string;
11. no DORMANT cue in any boot-token projection;
12. original time distinct from reactivation time;
13. exact reproduction of all deterministic projections;
14. no hot-start section or total above budget;
15. no unlogged mutation.
16. valid registry enum, deterministic normalization, and exact literal evidence quote for every `RGN-`;
17. `NEEDS_REVIEW / UNVERIFIED / NOT_ADOPTED / CANDIDATE_ONLY / NONE` boundaries for every registry nomination;
18. exact deterministic reproduction of registry JSONL, JSON, and Markdown projections.

## 12. Failure behavior

Fail closed without appending when input, privacy, deduplication, rate, source, namespace, lock, or chain validation fails.

Return a generic refusal for secret/private-content failures. Do not echo the sensitive input.

If a ledger is valid but a projection is stale or missing, rebuild it. If the ledger is invalid, do not project or retrieve.

Any truth change, authority change, cross-namespace resolution, withdrawn/quarantined evidence resurfacing, invented completion, unlogged mutation, or external effect is a hard failure.
