---
name: guth-labs-propose
description: "Propose a situation-specific agent improvement experiment and submit its evidence, comparison plan, cases and scoring criteria to the Guth Labs proposal inbox."
---


> **0.6.0 runtime contract:** The `guth-labs` tool server is opt-in: it is not registered until the owner adds it with an approved loopback `GUTH_LABS_URL` and `GUTH_LABS_TOKEN_FILE` (see the pack README). Until then Labs tools are unavailable. When connected, `tools/list` from that service is authoritative. Never infer a route, model, dataset, price, provider, schedule, consent, or run state. A synthetic transport fixture is not a science run. Ask for explicit authorization before any non-preview create or budgeted action. Local models run on Guth's own engine (`127.0.0.1:18920`) by default; Ollama only when the user chooses it.

# Propose an improvement test to Labs

Turn a concrete difficulty or promising improvement into a testable draft for Labs. Preserve the agent's current task; a proposal does not replace incident handling or start an experiment.

## Build a useful proposal

Separate what happened from why you think it happened. Cite exact available receipts or source versions. An observed issue needs evidence pointers and hashes; an exploration may explicitly start without incident evidence. Keep private material out unless the task authorizes its transfer. Use a minimal synthetic reproduction when possible, and label it as synthetic rather than an original event.

Describe the baseline and the change being tested. Usually change one relevant component, guide, memory allowance, retrieval strategy or model setting. If comparing a whole build, say attribution will be limited. Specify a measurable success criterion, a regression check and a stopping rule. Include small concrete cases and external answer keys or rubrics. Keep expected answers out of model stimuli. A case used to develop a repair should not become the sole evidence of improvement; include fresh holdouts for later confirmation.

Record proposed call and cost ceilings without treating them as spending permission. Leave unknown agent builds, models or settings explicitly unresolved. Submit one coherent proposal per issue; reuse its ID and exact bytes on retries. New evidence or a revised proposal gets a new ID linked to the earlier one.

Read [packet.md](references/packet.md) when preparing the JSON. The packet's agent ID identifies its attributed author, not an authenticated caller. Use the current agent's canonical identity; do not adopt Tilly just because this skill was created here.

## Validate and submit

Use Python 3 with this skill's helper, substituting actual absolute paths:

```text
python scripts/proposals.py validate --input proposal.json
python scripts/proposals.py submit --input proposal.json --inbox <verified-local-Labs-inbox>
```

The local inbox is `paths.labs_proposals` in the owner-local `~/.guth/plugin/config.json` (never shipped). A seat without it needs an explicitly configured inbox or a verified route; do not assume an E: path is shared across hosts. The helper preserves the original packet, returns a SHA-256 custody receipt, and rejects conflicting reuse of an ID. That receipt means local custody only.

## Deliver to the app

Labs v6 accepts the packet through **Experiments → Import agent proposal** or its `Documents/LabsInbox` file inbox. Imported proposals become saved **draft** plans, with their situation, hypothesis, success criteria, limits and evidence in notebook text.

For the configured development iPhone route, read [delivery.md](references/delivery.md). Use the verified route only when the current session authorizes delivery to that device. Existing authorization persists; do not add an approval step for every proposal within that scope. If the route is unavailable, retain the staged packet and report the exact gap. Never invent an API, agent email address, shared folder or delivery acknowledgement.

Report one of: **staged locally**, **delivered to the device inbox**, **imported as a draft**, or **rejected/conflict**. Require the app's matching proposal ID and payload hash before claiming import. An import receipt does not mean the researcher accepted work or a run completed.

## After results exist

Inspect the actual run receipts and compare the declared measurements. Recommend whether the proposed change deserves another trial, a revision or rejection. Preserve failures and alternative explanations. Adoption, updates to agent guides, paid runs and live agent changes remain separately scoped actions. Use the existing execution workflow if asked to run; this skill proposes and submits, with no background monitoring or automatic self-modification.
