# Field guide: Guth GitHub Engineering

## Documented GitHub capabilities

- GitHub flow is branch-based collaboration: create a branch, make and commit changes, open a pull request, review, merge after approval, then delete the branch when appropriate.
- Rulesets govern interactions with branches and tags; bypass actors are a configuration choice and are not inferred from repository membership.
- Code scanning reports identified code-security issues as repository alerts. It helps find and triage findings; it is not a substitute for design review or runtime authorization tests.
- GitHub Actions security guidance calls for least privilege and secrets handling because repository writers can read configured repository secrets. Pin and review third-party actions and restrict token permissions according to the actual workflow.

## Proposed Guth handoff record

This is a proposed record format, not a GitHub feature:

| Field | Why the reviewer needs it |
| --- | --- |
| Repository, base ref, head commit, PR URL/ID | Establishes the exact code under review. |
| Owner and effect boundary | Distinguishes preparing a candidate from merge, deployment, or migration authority. |
| Contract delta | Names caller, auth/RLS, input/output, errors, storage, compatibility, and rollback. |
| CI provenance | Names workflow file/revision, trigger, runner context, checks, artifact/attestation identifier when present, and limitations. |
| Evidence | Links tests, code-scanning results, review comments, screenshots, and production readback when separately authorized. |
| Rollout/rollback | Identifies owner, preconditions, stop condition, and restoration path. |

## Backend contract checklist

Before merging a backend change, record:

1. Exact principal and authorization path, including user/tenant scoping and any service identity.
2. Input schema, validation ownership, idempotency/concurrency behavior, response/error contract, and data classification.
3. Database/RLS/function change, migration order, compatibility window, and rollback or forward-fix plan.
4. Test proof for the authorized case, denied cross-user/tenant case, malformed input, retry/failure behavior, and existing-client compatibility.
5. Any missing proof. A TODO is not an acceptance result.

## CI and provenance checklist

- Use least-privileged workflow permissions and secret scope. Keep untrusted PR code from gaining credentials or deployment authority.
- Tie a result to a commit SHA and record whether it ran on the same source revision. Treat a run ID, artifact, and attestation as provenance only when actually produced and verified.
- Record the workflow event because pull-request, push, manual, and release events can differ in token/secrets exposure and code origin.
- Apply the repository's actual review requirements to CI workflow, deployment, access-control, and provenance changes. Existing user authorization still governs the work; preparing or reviewing a change does not require an extra approval ritual.

## Failure boundaries

Resolve the source repo, base ref, owner, target environment and applicable checks from available evidence. Continue independent inspection while any necessary input is missing; ask only when the missing detail blocks the requested action. Assess rollback in proportion to the change. Do not convert a green CI result into a release decision, a merged PR into deployment proof, or a repository role into backend authorization.
