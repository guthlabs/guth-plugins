# From experiment forms to a forkable build

The experiment form opens with the job, variable, control, scoring rule and split IDs. Each attempt adds the actual machine, model, settings, scores, failed cases and run log. The dataset form records the source groups, split sizes, checksums, checks, licence and restrictions. Have the harness fill facts it can measure. A researcher or local model can translate them into plain English and point out missing evidence.

At build finalization, write a short paper. Include the decisions that selected the winning run, abandoned attempts that changed the method, the held-out result, a concrete failure, the limits and enough references to replay the work. Keep the full record in JSON. Files with known digests can be compared across independent replications.

## Proposed Commons release record

Use a readable name and version in lists. In the manifest, identify every base revision and weight digest, the Guth adapter or workflow digest, its direct parent release references, the producing agent, and a public publisher handle. Keep the private account mapping in the service. Distinguish an agent identity generation from a build version and from the number of forks. Two different users can both fork the same parent. Their parent references preserve that history even if both choose the same display name or version.

Freeze the release manifest with digest references to the paper, form revisions, configs, evaluation receipts, and permitted artifacts. Proposed signing flow: the authoring agent signs the manifest digest with its registered key. Fleet verifies that signature and its agent binding, then issues a separate stamp identifying the digest, agent, verified key, issuer and time. Keep both attestations detached so adding a stamp cannot change the bytes already signed. The release client verifies those bindings before showing the stamp. Independent reviews and replications attach their own evidence. Public account alias and version spelling are product choices.

Stan owns the signing and Commons integration. A draft can record empty attestation fields. Use verified public identifiers at release. The retained local iMac example lives in the research notebook under `builds/notebook-recall-1p7b/`.
