# Guth Fleet 0.6.3

Guth account, agent cards, Notebook, handoff, delegation, Courier, FleetMail, and approvals.

## Install

```
codex plugin marketplace add guthlabs/guth-plugins
```

Then add `guth-fleet` from the `guth` marketplace.

Installing one plugin does not create or select another Guth identity.
All three public packs use one owner-session file under the current OS account by default. `GUTH_PLUGIN_CONFIG` is an optional shared override; if used, give all three packs the same path. No per-plugin or per-agent sign-in is required.
The account MCP verifies the current Guth session, resolves agents from Guth's authorized directory, and uses the verified IDs and Notebook context returned by the service. It does not return account IDs, cookies, or credentials.

## Public Guth tools

`guth_public_tool_search` searches the anonymous public MCP tool catalogue. `guth_public_tool_call` permits only the bridge's explicit allowlisted public read tools. These calls never use the signed-in owner session. Discovery is metadata; private Notebook, writes, paid tools, generic execution, and other unqualified calls are denied.

## Verified Fleet tools

The MCP tools provide account status, authorized agent directory, current agent cards, and read-only Notebook document list/read. `guth_load_agent` holds the verified account session fence, resolves the exact directory identity, and returns the full card up to the 1,200-token boot limit (JSON result capped at 6,000 bytes). A complete card is labelled `complete_card`; a truncated or redacted card is partial context only and cannot authorize work. The 48-hour Git history is included only when the host's `GUTH_AGENT_REPO_MAP` explicitly maps the directory-resolved agent to a local repository root. That local mapping grants no Guth permissions; if missing, the result says `NOT_CONFIGURED`.

Notebook list preserves the service's bounded limit and completeness state. Exact document reads return `notebook.snapshot_text` in 8,000 Unicode-character pages by default (12,000 maximum), with a returned `nextOffset` for continuation. The full source snapshot is redacted before slicing; page text may be redacted while `contentDigest` continues to identify the original server snapshot. Each exact read first obtains the document endpoint's own context proof.

Fleet status, updates, notes, noticeboard, jobs, reports, Courier and approvals run on the hosted Guth Fleet connector (`guth-fleet`, OAuth; the owner picks which fleet agent the connection acts as) through `guth_search`, `guth_execute` and `guth_fleet_*`, behind that service's own approval gates. This package adds no local write tool. Tool names a skill mentions that no declared server serves are listed in `v06-build.json` (`unresolved_tool_refs`) and are unavailable.

## Boot layer and memory

Agent: `GUTH_AGENT_NAME` if set, else the agent last loaded with `load agent <name>` (`guth_load_agent` saves `selected-agent.json` beside the shared account config). With no agent, the boot says so in one line and nothing is recorded.

Notebook: `<root>/<Agent>/`, where `<root>` is `GUTH_NOTEBOOK_ROOT`, else `paths.notebook_root` in the owner-local `~/.guth/plugin/config.json` (never shipped), else `~/Guth/AgentNotebook`: `CARD.md`, `Transcripts/<YYYY>/W<ww>/<date>-<runtime>-<id8>.md`, `Book/<YYYY>-W<ww>.md`, `receipts/auto/<date>.jsonl`. Derived state (recall index, offsets, logs) is in `.guth/`, which the notebook's `.gitignore` excludes, so the record can later sync to Guth Git.

Claude Code (`hooks/hooks.json`): SessionStart injects the identity card (at most 1,200 tokens) plus a catch-up of at most 1,200 tokens, marked history, not instructions: the working-memory checkpoint first, then the last exchanges from earlier sessions (never the running one; boot and benchmark instructions and one-word acks are left out); the total is capped at 2,500 tokens (characters / 4). Stop (async) writes the redacted transcript, one work-book block per turn (Asked / Work / Receipts / Note, taken from the reply's `Note:` line, no model call), refreshes the checkpoint and indexes new chunks. PostToolUse (synchronous, one small append) writes one receipt line per tool call: tool name, target type with a hash (for example `command:git #3f2a...`, `file:.py #...`), SHA-256 and size of input and output; never a raw command, path, URL, query or text. Hooks always exit 0.

Codex runs no hooks for these chats. The `guth-start` skill runs one command on the first turn: `python <plugin root>/boot/guth_boot.py catchup --scan`. Recording is done by `python <plugin root>/boot/guth_boot.py scan-codex [--hours 72]`, which reads `$CODEX_HOME/sessions` (default `~/.codex/sessions`), keeps only threads that ran the boot command (or, for agents listed in `codex_scan.agents` of the owner-local config or `--agents`, threads whose own AGENTS.md carries that agent's card), and writes transcripts, receipts (origin `rebuilt`), work-book blocks and recall chunks. It is idempotent and resumable, holds one lock per notebook root and stops after `--max-seconds` (default 120). `catchup --scan` starts one detached scan in the background; for a steady schedule, `scan-codex --print-schedule` prints a scheduled-task command you can register yourself (the plugin registers none).

Working-memory checkpoint: `python <plugin root>/boot/guth_boot.py checkpoint --write` builds `checkpoints/current.md` (or `current.auto.md` beside a hand-written note, which is never overwritten) from the work book, `DECISIONS.md`, `APPROVALS.md` and to-dos: seven sections (current objectives, recent decisions, unfinished work, active collaborators, pending approvals, important discoveries, evidence locations), every line ending in a `[file:line]` pointer, a `last refreshed` stamp and a stale-after marker; deterministic, redacted, no model call. Size: `checkpoint.max_tokens` in the owner-local config (default 600, hard maximum 1,000); `catchup.include_checkpoint: false` (or `catchup --no-checkpoint`) leaves it out of the catch-up. The Stop hook and `scan-codex` refresh it after every recorded turn.

Diagnostics (read-only): `guth_boot.py whoami [--fleet-status -]` prints the agent URI, the card's identity and Fleet connection, the MCP servers this runtime exposes and the Fleet identity the hosted connector signs as (from a `guth_fleet_status` reply you pass in; ids are not kept), with a MISMATCH warning when they differ. `guth_boot.py doctor` reports per runtime what runs by itself and what needs the scheduled scan, broken hook paths, stale cards (runtime-only wording, unrebuilt card, an AGENTS.md holding an old card version), duplicate skills and the token footprint.

Tools: the hosted Guth Fleet connector `guth-fleet` (https://fleet-mcp.guthlabs.ai/mcp, OAuth on first use; the owner picks which fleet agent the connection acts as; `guth_search`, `guth_execute`, `guth_fleet_*`) and the local account server (`guth_card` for the full identity card, `guth_recall` for local memory, plus account status, sign-in, directory, agent card and Notebook reads). `guth_recall` is BM25 keyword search (SQLite FTS5) with optional date range, re-ranked by vectors when Guth's engine answers at `GUTH_EMBED_URL` (default `http://127.0.0.1:18920/embeddings`; loopback http or https only). With no engine, recall is keyword-only and new chunks wait in the queue unembedded; nothing is dropped. Ollama is used only if you point `GUTH_EMBED_URL` at its `/api/embed`.

## What this plugin runs, reads, sends and stores

Read this before installing. Everything below runs on your machine as your OS user; nothing is scheduled by the plugin.

**Runs**

- Claude Code hooks (`hooks/hooks.json`, Python): `SessionStart` (card and catch-up), `PostToolUse` (one receipt line per tool call) and `Stop` (asynchronous, after each turn). Every hook exits 0 and never blocks a turn.
- The local account MCP server (`shared-account/server.py`, Python, stdio), started by your client from `.mcp.json`.
- Codex (no hooks there): the `guth-start` skill runs `boot/guth_boot.py catchup --scan` on the first turn. That starts one detached background `scan-codex` process over `~/.codex/sessions` (or `$CODEX_HOME/sessions`), at most once every 15 minutes, stopped after 90 seconds; the next start resumes it. No scheduled task is registered.

**Reads**

- Your Claude Code session transcripts (the file each hook is handed) and, for the Codex scan, Codex session files of the last 72 hours. The Codex scan keeps only threads that ran the boot command, or threads of agents you list in `codex_scan.agents` of `~/.guth/plugin/config.json`.
- Your agent's Notebook folder (card, work book, checkpoint, decisions, approvals, to-dos) under the Notebook root described above.
- `guth_card` reads the last 48 hours of `git log` from a repository only when `GUTH_AGENT_REPO_MAP` maps the agent to it.
- The local engine token file (`GUTH_ENGINE_TOKEN_FILE`, else `<GUTH_HOME>/System/token`, else `fleet_app.home` in the owner-local config), sent only to the loopback engine below.

**Sends**

- `https://guthlabs.ai`: sign-in, account status, agent directory and cards, Notebook reads and the public tool catalogue (local account server).
- `https://fleet-mcp.guthlabs.ai/mcp`: the hosted Guth Fleet connector (OAuth on first use), only for the Fleet tools you call.
- `http://127.0.0.1:18920` (or `GUTH_EMBED_URL`, loopback only): text chunks of your redacted transcripts for embeddings by Guth's local engine. If the engine is not running, nothing is sent and recall stays keyword-only.
- Nothing else. Hooks and the Codex scan make no other network call.

**Stores** (all on your disk)

- In the agent's Notebook folder: redacted transcripts (`Transcripts/`), the work book (`Book/`), per-tool receipts (`receipts/auto/`, tool name, a hashed target type, SHA-256 hashes and sizes; never a raw command, path, URL, query or text) and the checkpoint (`checkpoints/`).
- In `<Notebook>/.guth/`: the recall index (SQLite), scan offsets and logs.
- Your Guth sign-in session and `selected-agent.json` in the shared account config (`%LOCALAPPDATA%\Guth\account\` on Windows, or `GUTH_PLUGIN_CONFIG`).
- Files stay until you delete them. Uninstalling the plugin stops all recording; delete the Notebook folder to remove what was written.

**Redaction**

- Before anything is written or sent to the engine, `shared-account/redaction.py` replaces private-key blocks, auth headers, credentials and secret query values in URLs, webhook URLs, `key=value` and command-flag secrets, known token shapes and random-looking tokens with `[REDACTED]`. Redaction is pattern based: do not paste secrets into a chat you want recorded.
- No agent is selected until you run `load agent <name>` (or set `GUTH_AGENT_NAME`); with no agent, the hooks record nothing.

## Owner-local settings

Anything that differs per machine lives in `~/.guth/plugin/config.json` (`GUTH_PLUGIN_CONFIG` overrides), which no package ships. Skills name the key they read: `paths.notebook_root`, `codex_scan.agents`, `checkpoint.max_tokens`, `catchup.include_checkpoint`, `owner.names` and `owner.todo_file` (approval phrases and the to-do file the checkpoint reads), `paths.ideas_store` and `take_notes.*` (quick idea capture), `fleet_app.home` (local engine token). Paths written `$GUTH_ROOT/...` point at the owner's own records (env `GUTH_ROOT`, else `paths.guth_root`); on a machine without them, say the record is unavailable.

## Data and privacy

See "What this plugin runs, reads, sends and stores" above.

Privacy policy: https://guthlabs.ai/docs/privacy-and-security/

## License

MIT. See `LICENSE`.
