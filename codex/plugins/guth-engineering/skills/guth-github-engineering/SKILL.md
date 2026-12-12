---
name: guth-github-engineering
description: "Plan and review repository handoffs, branches, pull requests, backend contracts, CI provenance, and GitHub security controls for Guth engineering work."
---


> **0.6.0 runtime contract:** This skill is procedural guidance. Account and Fleet tools come from the Guth Fleet pack (install it once; it is not repeated here). Inspect current tools and the named checkout before acting. No tool or marketplace install grants repository access, deployment access, or approval. Do not claim a write or deploy capability unless the active host exposes it and the user authorized that specific action.

# Guth GitHub Engineering

For Stan's step-by-step procedure (real checkout, worktree per change, tests, merge gate, guarded deploy, UI screenshots, receipts), use `guth-stan-engineering` (owner-internal; not in the public plugins); this skill is the PR and CI evidence format it relies on. Fleet rule: workers push a branch and hand over the SHA; only Stan merges into stage0.

Use this skill when the result must be reviewable across a repository handoff, branch, pull request, backend contract, and CI evidence trail. Read [FIELD_GUIDE.md](references/FIELD_GUIDE.md) before recommending a workflow.

1. Identify the authoritative repository, base ref, exact working-tree state, owner, target environment, and existing required checks. Do not infer these from a domain name, a local folder name, or a previous task.
2. Make a narrow branch or candidate patch. State the interface contract: caller, authentication/authorization boundary, request/response shape, validation, persistence/RLS effects, error semantics, and compatibility/rollback constraint.
3. Use a pull request to make the change and its validation reviewable. Keep unrelated work out of the branch. Protect the target ref with the organization or repository rules that have actually been configured.
4. Bind CI evidence to the exact commit: workflow revision, event/trigger, dependency/action pinning policy, check result, artifact or attestation when one exists, and test limitations. A green check is evidence for the executed checks, not proof of all runtime properties.
5. Handoff with the commit/PR identity, changed interfaces, validation results, known gaps, rollout owner, rollback path, and approval/effect boundary.

## Guth proposed procedure

The handoff record above is a Guth working convention, not a claim that any GitHub ruleset, branch protection, action permission, CI system, or provenance mechanism is installed. Confirm repository settings and workflow behavior before relying on them.

Do not merge, push, create a PR, alter a ruleset, read secrets, or trigger a workflow merely because this skill is active.

## References

- [Field guide](references/FIELD_GUIDE.md): repository, PR, backend-contract, CI, provenance, and handoff checklist.
- [Sources](references/SOURCES.md): dated source-to-claim ledger.