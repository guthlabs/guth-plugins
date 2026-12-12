# Guth plugins

Guth Labs plugins for Claude Code and Codex, version 0.6.3.

| Plugin | What it does |
| --- | --- |
| [Guth Fleet](plugins/guth-fleet) | Guth account, agent cards, Notebook, handoff, delegation, Courier, FleetMail, and approvals. |
| [Guth Engineering](plugins/guth-engineering) | Guth code, Cloudflare, GitHub, Apple app building, security, and deployment engineering. |
| [Guth Labs](plugins/guth-labs) | Guth Labs instruments, experiments, research logging, LoRA, and local models. |

Guth Engineering and Guth Labs use the account, recall and Fleet tools that Guth Fleet registers, so install Guth Fleet as well.

## Install in Claude Code

```
/plugin marketplace add guthlabs/guth-plugins
/plugin install guth-fleet@guth
/plugin install guth-engineering@guth
/plugin install guth-labs@guth
```

## Install in Codex

```
codex plugin marketplace add guthlabs/guth-plugins
```

Then add the plugins from the `guth` marketplace. The Codex builds are in `codex/plugins/`, and the Claude Code builds are in `plugins/`.

## Before you install Guth Fleet

Guth Fleet runs hooks that read your session transcripts. It writes redacted copies, a work book and per-tool receipts to your own disk. It also talks to guthlabs.ai, to the hosted Fleet connector and to Guth's local engine on 127.0.0.1. Its README, [plugins/guth-fleet/README.md](plugins/guth-fleet/README.md), lists everything it runs, reads, sends and stores.

Privacy policy: https://guthlabs.ai/docs/privacy-and-security/

## License

MIT. See [LICENSE](LICENSE).
