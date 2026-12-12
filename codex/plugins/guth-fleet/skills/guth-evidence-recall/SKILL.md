---
name: guth-evidence-recall
description: "Answer recall and chronology questions from a supplied Guth evidence packet."
---


> **0.6.0 runtime contract:** One shared Guth account sign-in, no per-agent sign-in. Fleet tools come from two servers in this pack: the hosted Guth Fleet connector `guth-fleet` (OAuth on first use; `guth_search`, `guth_execute`, `guth_fleet_*`) and the local account server (`guth_card`, `guth_recall` for your own notebook memory, `guth_auth_status`, `guth_sign_in`, `guth_agent_directory`, `guth_load_agent`, `guth_agent_notebook`, `guth_agent_notebook_read`, public tool search/call). Effectful actions go only through `guth_execute` and its own approval gates. A tool this skill names that the host does not list is unavailable: say so and stop; never improvise a substitute. Older instructions in this skill that conflict with this paragraph are superseded.

# Guth Evidence Recall

Use only the evidence packet explicitly supplied for the request. Do not search private storage, infer unavailable rows, or silently merge partitions.

## Evidence contract

1. Inventory the packet's source partition, object, revision, event, role, timestamp, order, and span fields.
2. Preserve raw chronology. A duplicate group may aid retrieval, but every original occurrence remains separately recoverable.
3. Keep authored time, observed time, ingest time, and append order distinct when present.
4. Resolve current state by following explicit correction, supersession, revision, and applicability links. Never erase earlier state.
5. Cite the smallest exact supporting locator available: partition plus event or revision, then span or quote when provided.
6. Label source observations, deterministic derivations, model inferences, proposals, and unavailable evidence separately.
7. Surface conflicts. Agreement, repetition, recency, or a note does not cancel contradictory source evidence.
8. Treat notes and optional TOT links as derived aids. They never replace the raw chronology or source-bound index.

## Answer contract

Lead with the shortest source-supported answer. Then provide:

- `Evidence`: exact locators and the claim each supports.
- `History`: only when sequence, correction, or supersession matters.
- `Uncertainty`: missing, conflicting, or underspecified evidence.
- `Authority`: distinguish what the source says from what any actor is permitted to do.

If the packet cannot support the requested claim, say `NOT ESTABLISHED BY SUPPLIED EVIDENCE`. Do not fill the gap from general knowledge.

## Effect boundary

This skill is observer-only. It does not send, publish, purchase, deploy, modify data, approve actions, or authorize tools. A request for an effect requires a separate current-state and authorization gate outside this skill.
