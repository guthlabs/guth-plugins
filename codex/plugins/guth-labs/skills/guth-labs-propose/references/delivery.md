# Deliver a proposal to development Labs

The portable route is the app's **Experiments → Import agent proposal** JSON picker. A local custody folder is not a network service. Install this skill on each agent seat that will use it and configure that seat's real route.

A development route to a phone, when the owner has set one up, is recorded as `device-route.json` in the local inbox (`paths.labs_proposals` in the owner-local config). It uses the existing SSH identity reference and Apple's `devicectl` to copy a packet into the installed `ai.guthlabs.labs.phoneprototype` app. The route contains no private key bytes. It is not a production agent messaging endpoint or proof of sender identity.

After staging, deliver the returned packet path:

```text
python scripts/deliver.py deliver --packet <absolute-packet-path> --route <absolute-route-json> --output <new-evidence-directory>
```

The helper validates the packet, copies exact bytes to Mac staging, verifies the hash there, and copies a UUID-and-hash-named file to `Documents/LabsInbox`. It does not launch or terminate the app, start an experiment, or change an agent. Open **Experiments → Refresh agent inbox** in Labs v6 to import it. Labs also scans when the preparation view appears.

Check the native receipt in a separate bounded operation:

```text
python scripts/deliver.py check --packet <absolute-packet-path> --route <absolute-route-json> --output <new-evidence-directory>
```

Only a receipt with the matching proposal ID, payload SHA-256, imported plan ID, and `imported` or `duplicate` status establishes draft import. A missing receipt, locked phone, SSH failure or unavailable app leaves the delivery/import state unresolved; preserve the evidence and staged packet. Do not repeatedly poll. Once the user opens or refreshes Labs, check again using the same packet.

`device-route.json` requires `transport=ssh_devicectl`, `sshHost`, `sshUser`, `identityFile` (path only), `deviceID`, `bundleID`, and absolute `remoteStaging`. Requalify the route after a host, device or bundle change. Use strict existing SSH host verification; do not change credentials or accept a new host key automatically. On other seats, configure a supported route or use manual file import; do not invent access to another seat's drive.
