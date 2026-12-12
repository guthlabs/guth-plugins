# Guth Labs 0.6.3

Guth Labs instruments, experiments, research logging, LoRA, and local models.

## Install

```
codex plugin marketplace add guthlabs/guth-plugins
```

Then add `guth-labs` from the `guth` marketplace.

Install Guth Fleet as well: it registers the account, recall and Fleet tools this pack's skills use.

Installing one plugin does not create or select another Guth identity.
All three public packs use one owner-session file under the current OS account by default. `GUTH_PLUGIN_CONFIG` is an optional shared override; if used, give all three packs the same path. No per-plugin or per-agent sign-in is required.
The account MCP verifies the current Guth session, resolves agents from Guth's authorized directory, and uses the verified IDs and Notebook context returned by the service. It does not return account IDs, cookies, or credentials.

## Requires Guth Fleet

Account, agent-card, recall and Fleet tools are registered once, by the Guth Fleet pack. Install Guth Fleet as well; this pack lists no MCP server of its own, so the same tools are never registered twice.

## Labs service (opt-in)

The Labs tool server ships in `labs-mcp/stdio.mjs` but is not registered, so a fresh install never starts a server that cannot connect. To use it, add this entry to your MCP settings with an owner-approved loopback Labs service and token file (no URL, token, model, dataset, experiment or job is configured in this package):

```json
{
  "guth-labs": {
    "type": "stdio",
    "command": "node",
    "args": [
      "${PLUGIN_ROOT}/labs-mcp/stdio.mjs"
    ],
    "cwd": "${PLUGIN_ROOT}",
    "env": {
      "GUTH_LABS_URL": "http://127.0.0.1:<port>",
      "GUTH_LABS_TOKEN_FILE": "<absolute path to token file>"
    }
  }
}
```

The Labs tool server can create or control experiments when deliberately connected to a real authorized service. Authorize any run and budget separately.

## Owner-local settings

Anything that differs per machine lives in `~/.guth/plugin/config.json` (`GUTH_PLUGIN_CONFIG` overrides), which no package ships. Skills name the key they read: `paths.labs_proposals` (Labs proposal inbox), `tools.agent_keys` or env `GUTH_AGENT_KEYS` (the identity-key tool that signs manifests), env `TILLY_LABS_ROOT` (run-card root, default `~/Guth/AgentNotebook/Labs`). Paths written `$GUTH_ROOT/...` point at the owner's own records (env `GUTH_ROOT`, else `paths.guth_root`); on a machine without them, say the record is unavailable.

## Data and privacy

This pack is instructions only: it runs no hook, starts no server and sends nothing by itself. What it reads or sends is whatever the tools you approve in a session do; the account and Fleet tools come from Guth Fleet (see its README).

Privacy policy: https://guthlabs.ai/docs/privacy-and-security/

## License

MIT. See `LICENSE`.
