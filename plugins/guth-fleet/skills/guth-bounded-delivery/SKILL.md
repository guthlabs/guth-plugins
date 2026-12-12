---
name: guth-bounded-delivery
description: "Plan a Guth build as bounded, exclusively owned slices and accept each on evidence."
---


> **0.6.0 runtime contract:** One shared Guth account sign-in, no per-agent sign-in. Fleet tools come from two servers in this pack: the hosted Guth Fleet connector `guth-fleet` (OAuth on first use; `guth_search`, `guth_execute`, `guth_fleet_*`) and the local account server (`guth_card`, `guth_recall` for your own notebook memory, `guth_auth_status`, `guth_sign_in`, `guth_agent_directory`, `guth_load_agent`, `guth_agent_notebook`, `guth_agent_notebook_read`, public tool search/call). Effectful actions go only through `guth_execute` and its own approval gates. A tool this skill names that the host does not list is unavailable: say so and stop; never improvise a substitute. Older instructions in this skill that conflict with this paragraph are superseded.

# Guth bounded delivery

See also: `guth-model-routing` (in the Guth Labs plugin) is the routing hub; start there when unsure which routing skill fits.

Use this when a Guth implementation can be split into independently owned outputs. For specialist selection, use the existing `guth-specialist-router` skill and Tim's retained specialist definitions; this skill does not create another router or a persistent Agent.

## Plan work before dispatch

For each independently useful deliverable, record its direct owner, exact writable files, read-only sources, acceptance evidence, dependency, and stop condition. One owner integrates each shared file, build target, simulator/device, or shared output directory. Do not dispatch overlapping write sets.

Choose the smallest sufficient worker from the active runtime's available models. The current routing policy suggests Luna for narrow lookup, Terra for bounded implementation, Sol for demanding implementation/review, and Astra for difficult integration or final judgment. Record requested versus observed model/effort; unavailable observations remain unknown. Dispatch independent workers before waiting, while the lead performs its own non-overlapping work.

When a fitting saved specialist exists, bind the temporary worker to its stable reference/revision and load only the relevant field-guide, tools, sources, and prior receipt pointers. Preserve the returned result and receipts after review. A temporary worker label does not create a durable identity, and a saved specialist does not prove that a tool or access is available now.

## Accept by evidence level

Read [the source basis](references/source_basis.md) before treating a result as accepted. State the highest level actually observed, separately:

1. source change written and hash/diff reviewed;
2. named build or test passed;
3. installed and launched;
4. visually checked in the implicated state; and
5. live-service behavior verified.

Do not advance through a level by implication. Include failed checks, unrun checks, source drift, held effects, and remaining requirements in the readback.

## Concise handoff

Return the ownership plan, worker/specialist bindings and routing policy revision, exact result paths and hashes, validation outcome, acceptance level, and unresolved requirements. Keep the result tied to the tested object and environment.
