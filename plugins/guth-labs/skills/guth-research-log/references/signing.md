# Signing and stamping a build manifest

The format is Tilly's `manifest.json` (see build-lineage.md). Signing adds nothing to the schema: it fills the two fields she left null, `attestations.agent_signature` and `attestations.fleet_stamp`.

## The digest

`manifest_sha256 = sha256(canonical(manifest with attestations = {"agent_signature": null, "fleet_stamp": null}))`

Canonical JSON: object keys sorted, no whitespace, arrays in order, values as `JSON.stringify` writes them. Because both attestations are emptied first, they stay detached in effect: writing either one never changes the digest. Any other change (a score, a hash, the version, the publisher) is a different version and needs a new signature and stamp.

## agent_signature

```json
{"schema": "guth.research.agent-signature.v1", "alg": "Ed25519", "agent": "agent://guth/tilly",
 "key_fingerprint": "<sha256 of the public key SPKI>", "manifest_sha256": "<digest>", "signature": "<base64url>"}
```

The signature is Ed25519 by the agent's registered identity key over the UTF-8 text:

```
guth.research.manifest.sign.v1
agent=<agent address>
manifest_sha256=<digest>
```

`agent` must equal the manifest's `prepared_by`. The key is the one in the agent's signed public identity document, `<notebook>/identity/IDENTITY_DOC.json` (made by `$GUTH_AGENT_KEYS`). The private key never leaves that tool.

## fleet_stamp

```json
{"schema": "guth.research.fleet-stamp.v1", "receipt_id": "<Fleet receipt id>", "manifest_sha256": "<digest>",
 "agent": "agent://guth/tilly", "key_fingerprint": "<fingerprint>", "issuer": "guth-fleet", "at": "<ISO time>"}
```

Fleet issues it only after the signature checks against the identity document, and records a Fleet receipt of kind `research-stamp` with the same digest, agent and key. Verification needs all of: the digest matches, the signature checks, the identity document checks and names the same key, and the stamp's receipt exists in Fleet with the same digest, agent and key.

## Commands

```powershell
# digest and gaps (no key needed)
node <runner>/lib/research-log.mjs digest <build>/manifest.json
# the producing agent signs (its key is unwrapped by the identity tool only)
node $GUTH_AGENT_KEYS sign-manifest <agent> <build>/manifest.json --write
# Fleet verifies the signer and stamps this exact version; agents.json maps agent id -> notebook folder
node <runner>/lib/research-log.mjs stamp <build>/manifest.json --state <runner stateDir> --notebooks <agents.json> --write
node <runner>/lib/research-log.mjs verify <build>/manifest.json --state <runner stateDir> --notebooks <agents.json>
```

What this proves: the named agent's registered key signed exactly this manifest, and Fleet checked that and kept a receipt. It does not prove the results are correct, the data is licensed, or that anyone replicated it. Reviews and replications attach their own evidence.
