# Guth Engineering 0.6.3

Guth code, Cloudflare, GitHub, Apple app building, security, and deployment engineering.

## Install

```
codex plugin marketplace add guthlabs/guth-plugins
```

Then add `guth-engineering` from the `guth` marketplace.

Install Guth Fleet as well: it registers the account, recall and Fleet tools this pack's skills use.

Installing one plugin does not create or select another Guth identity.
All three public packs use one owner-session file under the current OS account by default. `GUTH_PLUGIN_CONFIG` is an optional shared override; if used, give all three packs the same path. No per-plugin or per-agent sign-in is required.
The account MCP verifies the current Guth session, resolves agents from Guth's authorized directory, and uses the verified IDs and Notebook context returned by the service. It does not return account IDs, cookies, or credentials.

## Requires Guth Fleet

Account, agent-card, recall and Fleet tools are registered once, by the Guth Fleet pack. Install Guth Fleet as well; this pack lists no MCP server of its own, so the same tools are never registered twice.

## Runtime

This plugin supplies instructions and current owner-session status. It does not deploy code or perform a write without a supported tool and explicit user authorization.

## Owner-local settings

Anything that differs per machine lives in `~/.guth/plugin/config.json` (`GUTH_PLUGIN_CONFIG` overrides), which no package ships. Skills name the key they read: `paths.cloudflare_workbench` (Cloudflare research and workbench folder). Paths written `$GUTH_ROOT/...` point at the owner's own records (env `GUTH_ROOT`, else `paths.guth_root`); on a machine without them, say the record is unavailable.

## Data and privacy

This pack is instructions only: it runs no hook, starts no server and sends nothing by itself. What it reads or sends is whatever the tools you approve in a session do; the account and Fleet tools come from Guth Fleet (see its README).

Privacy policy: https://guthlabs.ai/docs/privacy-and-security/

## License

MIT. See `LICENSE`.
