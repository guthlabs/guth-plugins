---
name: guth-take-notes
description: "Capture notes, to-dos and ideas into the notes store when explicitly asked."
---


> **0.6.0 runtime contract:** One shared Guth account sign-in, no per-agent sign-in. Fleet tools come from two servers in this pack: the hosted Guth Fleet connector `guth-fleet` (OAuth on first use; `guth_search`, `guth_execute`, `guth_fleet_*`) and the local account server (`guth_card`, `guth_recall` for your own notebook memory, `guth_auth_status`, `guth_sign_in`, `guth_agent_directory`, `guth_load_agent`, `guth_agent_notebook`, `guth_agent_notebook_read`, public tool search/call). Effectful actions go only through `guth_execute` and its own approval gates. A tool this skill names that the host does not list is unavailable: say so and stop; never improvise a substitute. Older instructions in this skill that conflict with this paragraph are superseded.

# Guth Take Notes

Create inspectable note candidates while keeping evidence, synthesis, truth, and authority separate.

## Start safely

1. Read [references/MEMORY_CONTRACT.md](references/MEMORY_CONTRACT.md) before capturing or retrieving.
2. Require an explicit `$guth-take-notes` invocation or one of the exact literal triggers listed in the contract. The owner's separately requested [quick idea capture](#quick-idea-capture-merged-from-guth-ideas) route below also supplies explicit capture authorization for the owner's idea announcements and normalizes them to `new idea`; that quick-capture route skips research and resumes the current task. Do not treat ordinary conversation, enthusiasm, speculation, or a possible future action as activation.
3. Confirm the destination is a bounded local draft store.
4. Refuse to capture credentials, secrets, private third-party content, or inferred sensitive intent.
5. Keep `authority: NONE`, `effect_ceiling: READ_DRAFT_ONLY`, `verification: UNVERIFIED`, and `adoption: NOT_ADOPTED`.

## Capture a note candidate

1. Preserve the user's exact words in `verbatim`.
2. Write the shortest human-readable note that uniquely distinguishes the idea. Do not force two words.
3. Classify only as a decision/correction, commitment/deadline, project/owner, durable preference, unresolved blocker, contradiction, source/receipt pointer, distinctive idea, or explicit general note.
4. Choose one to eight concise cues. Test whether each cue distinguishes the intended note from nearby candidates.
5. When the explicit note contains a durable idea, add up to eight literal, source-linked registry nominations using the taxonomy below. A nomination is classification only.
6. Mark calendar and backlog requests as projections only. Never write a live calendar or backlog from this skill.
7. Prepare one JSON input following the contract and run:

```powershell
python scripts/capture_candidate.py --input <capture.json> --store <draft-store> --report <capture-report.json>
python scripts/project_store.py --store <draft-store>
python scripts/validate_store.py --store <draft-store> --report <validation.json>
```

8. Return the created candidate/receipt/registry-nomination IDs, source locator, and `NEEDS_REVIEW` status. Do not say the note is adopted, true, remembered, owned, available, scheduled, or authorized.

## Bank an idea or to-do candidate

Treat `bank this` as an explicit founder capture command.

1. Preserve the complete relevant founder span in `verbatim`; do not reduce away conditions, warnings, sequencing, or deferral language.
2. Split materially distinct concepts into separate candidates that share the same source envelope. Keep one human review index linking the candidates to the source turn.
3. Use `distinctive_idea` plus `IDEA` for a concept. Use the closest note category plus `NOTE` for a correction, durable preference, decision, blocker, or source pointer.
4. Set `projection_target: BACKLOG` only when the owner asks for later review or action. This creates a backlog projection candidate, not a scheduled task.
5. Add `BACKLOG_SPARK` when the literal text supports a future-review idea. Add other registry types only when the exact term or concept is literal.
6. Record the intended review gate in the short note when stated, such as `after architecture freeze` or `during website audit`. Do not invent a date, owner, priority, or completion state.
7. Return the bank IDs, concise titles, review gates, and `NEEDS_REVIEW / NOT_ADOPTED / AUTHORITY NONE` boundary.

## Run a small provisional research scout

After the source-linked capture succeeds, add a compact research card for each materially distinct banked idea when public research can improve later review.

1. Capture first. Never let search results replace, rewrite, or silently expand the owner's source span.
2. Derive the smallest non-sensitive search phrase from the banked idea. Never send credentials, private transcripts, tenant content, hidden IDs, or inferred sensitive intent to a provider.
3. Check current local precedents first, then consult at most three current primary or authoritative public sources. Stop earlier when the idea is sufficiently oriented.
4. Record only: the question searched, sources and access dates, two to five provisional findings, contradictions or uncertainty, and the larger research needed when the idea is activated.
5. Label the card `PROVISIONAL_RESEARCH / NEEDS_REVIEW / UNVERIFIED / NOT_ADOPTED / AUTHORITY NONE / NO EFFECT` and link it to the `IDEA-` record in the human review index. A research card is a navigation aid, not founder evidence, truth, adoption, or permission.
6. Do not spend money, invoke a paid provider, contact anyone, or change an external system without separate authority. If current authoritative research is unavailable, record `RESEARCH_UNAVAILABLE` and keep the captured idea intact.
7. Skip the scout for a pure correction, private note, sensitive span, or a command whose meaning does not benefit from external orientation.

## Label idea registries

Use exactly one or more of these types only when the term and supporting quote are literal in the captured evidence:

- `FORD_VISION`: an industry-shaping future infrastructure or organizing idea.
- `NAMESPACE`: an exact name, App Store/domain/mark candidate, or observed namespace record.
- `PRODUCT`: a user-facing app, service, program, or product concept.
- `STANDARD`: a proposed cross-fleet vocabulary, schema, interface, or compatibility contract.
- `EXPERIMENT`: a testable research or evaluation proposal.
- `PUBLICATION`: a paper, video, lecture, demo, or public-research concept.
- `IP_LEAD`: a possible patent, defensibility, or research-claim lead; never a patentability claim.
- `BACKLOG_SPARK`: a distinctive idea worth preserving without current priority or commitment.

Set nomination mode to `EXPLICIT_USER` when the user directly labels the idea and to `EXPLICIT_NOTE_SESSION_AUTO` when the skill nominates a label during an explicitly invoked note session. Use `DIRECT_TEXT` for literal text and `SOURCE_TRANSCRIPTION` for a hash-bound image or audio transcription. Never infer availability, ownership, adoption, priority, patentability, or product commitment.

## Nominate automatic candidates only through a separately adopted route

Interactive use of this skill does not self-activate automatic capture. A separately reviewed and adopted automation may submit `mode: auto` candidates through the deterministic core. Rate-limit and deduplicate before append. Skip ordinary banter, repeated context, vague associations, secrets, private third-party content, and any inference about sensitive intent. Never silently promote a nomination.

Treat a model self-ping as a reviewable nomination only. Let deterministic policy - not the model - change route accessibility.

## Retrieve

Follow this ladder:

1. literal cue or stable ID;
2. human note or knowledge card;
3. typed one-hop links and original chronology neighbors;
4. project, backlog, or calendar projection context;
5. lexical or semantic candidate discovery;
6. tenant, sensitivity, verification, withdrawal, quarantine, and contradiction filters;
7. exact source spans, hashes, and receipts.

Run the local resolver with the caller's exact tenant and namespace:

```powershell
python scripts/resolve_query.py --store <draft-store> --query "<cue-or-question>" --tenant-id <tenant> --namespace <namespace>
```

Return exactly one status: `RESOLVED`, `AMBIGUOUS`, `WITHHELD`, or `NOT_FOUND`.

The pilot implements deterministic literal and lexical discovery, not an embedding or external semantic service. Never claim "I remember" from a lexical or semantic match alone. Cite exact evidence before using recognition language. Chronology does not prove causation.

## Preserve the five planes

- Capture: `NTE-`, `NOTE-`, `IDEA-`, and typed `RGN-` registry nominations.
- Exact evidence/black box: immutable `EV-` envelopes.
- Synthesis/index: `KID-`, typed `LNK-`, and `RTE-` routes.
- Truth/adoption: separate verification, contradiction, and adoption states.
- Authority/effects: always `NONE/READ_DRAFT_ONLY` in this pilot.

Accessibility, verification, importance, and obligation are separate dimensions. DORMANT means zero boot-token cost, never deletion. Preserve original event time separately from reactivation time.

## Close out

Generate and validate `clipboard.md`, `registry-index.md`, `registry-index.json`, `remembrance-string.txt`, `closeout.md`, and `hot-start.json`. Keep only cues in the visible remembrance string - never hidden IDs. Registry nominations never alter salience, truth, priority, or obligation. A review notebook or idea bank is an index projection, never boot authority. Boot only the last one or two generations immediately. Treat full-history traversal as a separate authority-null process over frozen sources that emits candidates only.

Use `python scripts/run_acceptance_tests.py --store <fresh-fixture-store> --report <acceptance.json>` only for bounded synthetic validation. A passing result is mechanism evidence, not adoption or production readiness.

## Quick idea capture (merged from guth-ideas)

The owner's standing instruction authorizes conversational idea capture whenever the owner announces an idea. This is a foreground skill, not a listener or scheduled job.

### Capture without derailing

1. Recognize an actual announcement by the owner, including obvious typos. A quoted trigger in a document, an agent's suggestion, or ordinary brainstorming does not activate capture by itself. Honor "don't log this" and other explicit exceptions.
2. Keep a short bookmark of the current task and next step. Continue independent work while the owner types. If the owner has only announced an idea, wait for its content; do not invent a title or save the announcement as the idea.
3. Capture the idea in the same message or a clearly related following message. Keep conditions and deferrals. Preserve the exact text separately from a concise title and summary. Split only materially independent ideas.
4. Save using the existing recorder below, then acknowledge in one sentence, such as "Logged: [title]. Back to the instrument cards." The files contain the detailed receipt; do not dump internal status fields into the conversation.
5. Resume the bookmarked work. Do not automatically research, critique, rank, assign, schedule, embed, publish, or implement the idea. If the owner separately asks to act on it, follow that instruction in addition to capturing it.

### Existing recorder and destination

- Human entry: `~/Guth/Ideas.md`.
- Local store (`<ideas store>` below): `paths.ideas_store` in the owner-local `~/.guth/plugin/config.json`, else `~/Guth/Ideas`.
- Tenant, namespace and actor (`<tenant>`, `<ideas namespace>`, `<actor>` below): `take_notes.tenant_id`, `take_notes.ideas_namespace` and `take_notes.actor` in the same config, else `personal`, `owner-ideas` and `owner`.
- Reuse this skill's [capture contract](references/MEMORY_CONTRACT.md). Read that contract before a capture. This quick-capture route supplies the standing trigger authorization and omits the research scout because the owner asked to stay on task.
- Recorder scripts: `scripts/`, resolved relative to this loaded `SKILL.md`.
- Python on this PC: `python`.

For the recorder, normalize the announcement to `trigger: "new idea"`, `mode: "explicit"`, `category: "distinctive_idea"`, and `note_type: "IDEA"`. This normalization does not change the owner's verbatim words. Use `projection_target: "NONE"` unless the owner explicitly requests a later-action projection. Registry nominations are optional and must follow the existing literal-evidence rules.

Prepare the JSON required by the capture contract. Bind it to the exact visible source turn, its task ID and available timestamp. If the original turn timestamp is unavailable, save a UTF-8 local snapshot, hash those exact bytes, and identify it as a local snapshot with its capture timestamp; do not pretend that time is the original chat event. Keep source snapshots and their origin metadata in `source-spans/` within the store, with the raw source and agent summary separate. Never read a whole transcript just to capture a visible turn.

Keep one immutable request JSON per source/idea in `requests/`. Use a stable request ID based on task ID plus message ID, or the exact source hash when no message ID is available, and an idea ordinal. Before retrying, reuse that same JSON, timestamps, source hash and request ID. Changing the summary on retry is a new request, not deduplication.

Run sequentially. Resolve the bundled recorder directory from the loaded `guth-take-notes/SKILL.md`; do not assume the process working directory or a separate global skill install. Substitute the remaining absolute paths:

```powershell
$guthTakeNotesSkillRoot = Split-Path -Parent '<absolute path of the loaded guth-take-notes/SKILL.md>'
$guthTakeNotesScripts = (Resolve-Path -LiteralPath (Join-Path $guthTakeNotesSkillRoot 'scripts')).Path
& python (Join-Path $guthTakeNotesScripts 'capture_candidate.py') --input <request.json> --store "<ideas store>" --report <receipt.json>
& python (Join-Path $guthTakeNotesScripts 'project_store.py') --store "<ideas store>"
& python (Join-Path $guthTakeNotesScripts 'validate_store.py') --store "<ideas store>" --report <validation.json>
```

Only report "logged" after the append (or duplicate receipt) and verification succeed. On failure preserve the current task and explain the capture failure briefly; never silently drop the idea or claim success. Do not create projections for an empty store.

Keep `~/Guth/Ideas.md` as a simple human index: title, capture date, IDEA ID, source link, and receipt link. The ledger is the record; this page is a navigation view. Ideas remain `NEEDS_REVIEW / NOT_ADOPTED`; recording an idea gives no implementation authority and makes no cloud-sync claim.

### Follow-ups and continuity

- Corrections and additions preserve earlier evidence. The current recorder does not provide a general note-revision command: capture the new source as a separate candidate and cross-link the related IDEA IDs in the human index. Do not claim to have appended a formal revision or rewrite a ledger line.
- For an announcement awaiting content, save only a small task-specific `pending/<task-id>.json` with state `AWAITING_IDEA`, announcement source, and the work bookmark. This is capture state, not an idea record. Mark it `CAPTURED` after success, or `CANCELLED` if the owner withdraws it. A clear return to another topic does not turn that topic into the idea.
- Read only the current task's pending file when needed. On a handoff, include its exact path. Do not load all ideas into boot or treat them as a backlog.
- Retrieve a saved idea by a cue or IDEA ID using the existing `resolve_query.py` with `--tenant-id <tenant> --namespace <ideas namespace>`; inspect the linked source before making claims about what the owner said.

### Quick behavioral checks

- "I just had an idea, I'll type it next" → pending capture; no IDEA record yet.
- "I have an idea: let cards share saved presets" → save the actual idea and resume the active task.
- Retrying the same saved request → one IDEA record and a duplicate receipt.
- "Actually, make those presets private" → source-linked addition; original words retained.
- "Don't log this one" → no capture.
