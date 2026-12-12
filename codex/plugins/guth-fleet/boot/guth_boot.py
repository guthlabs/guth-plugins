"""Guth Fleet boot layer: identity card + catch-up at start, transcripts + work book + receipts + recall after every turn.

Claude Code runs it from the Fleet plugin's hooks/hooks.json:
  hook-start    SessionStart: card + catch-up for the selected agent, hard-capped at BOOT_TOKEN_CAP (chars/4)
  hook-stop     Stop (async): redacted transcript, one work-book block per turn, recall ingest (engine down: chunks queue)
  hook-receipt  PostToolUse (synchronous, small): one receipt line: tool name, target type + hash, hash + size of input and
                output; never raw values (no command, path, URL, query or text)
Codex Desktop runs no hooks for these chats, so there:
  catchup       the guth-start skill's ONE first-turn command: prints the same boot text as plain text
  scan-codex    Codex sessions -> transcripts + receipts (origin "rebuilt") + work book + ingest; idempotent, resumable,
                bounded (--max-seconds), one at a time (lock). Run by `catchup --scan`, the Guth app or a scheduled task
                (`scan-codex --print-schedule` prints one; the plugin registers nothing)
Also: `search` (hybrid recall from a shell), `ingest`, `checkpoint [--write]` (working-memory checkpoint from the work book),
`whoami` (agent URI vs card vs the Fleet identity the connector signs as) and `doctor` (read-only health report). The shared account MCP serves `guth_card` and `guth_recall` from here.

Agent: GUTH_AGENT_NAME, else the agent last loaded with `load agent <name>` (guth_load_agent writes selected-agent.json
beside the shared account config), else nothing is recorded and the boot says so in one line.
Every hook path exits 0 and never blocks the session; errors go to <notebook>/.guth/state/boot.log.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True  # never leave __pycache__ inside the installed plugin
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
import notebook_memory as nm  # noqa: E402

VERSION = "0.6.3"
BOOT_TOKEN_CAP = 2500
CARD_TOKEN_CAP = 1200
CATCHUP_TOKEN_CAP = 1200   # catch-up block: working-memory checkpoint + earlier exchanges
SELECTION_FILE = "selected-agent.json"
MARKER = "[guth-boot agent={agent}]"
MARKER_RE = re.compile(r"\[guth-boot agent=([A-Za-z0-9 _.\-]{1,64})\]")
NO_AGENT = ("Guth: no agent selected, so nothing is loaded or recorded. Say `load agent <name>` (Guth Fleet) "
            "or set GUTH_AGENT_NAME, then start a new chat.")


# ---------------------------------------------------------------- agent selection

def account_dir() -> Path | None:
    configured = os.environ.get("GUTH_PLUGIN_CONFIG", "").strip()
    if configured:
        return Path(configured).parent if Path(configured).is_absolute() else None
    lad = os.environ.get("LOCALAPPDATA", "")
    if lad and Path(lad).is_absolute():
        return Path(lad) / "Guth" / "account"
    if os.name == "nt":
        return Path.home() / "AppData" / "Local" / "Guth" / "account"
    return Path.home() / ".guth" / "account"


def read_selection() -> dict | None:
    base = account_dir()
    path = base / SELECTION_FILE if base else None
    if not path or not path.is_file() or path.is_symlink():
        return None
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(value, dict) or value.get("schema") != "guth.selected_agent.v1" or not nm.safe_agent(value.get("agent")):
        return None
    return value


def selected_agent() -> tuple[str | None, dict | None]:
    env = os.environ.get("GUTH_AGENT_NAME", "").strip()
    if env:
        return nm.safe_agent(env), None
    sel = read_selection()
    return (nm.safe_agent(sel["agent"]), sel) if sel else (None, None)


def load_card(agent: str, selection: dict | None) -> tuple[str, str]:
    nb = nm.agent_dir(agent)
    card_file = nb / "CARD.md"
    if card_file.is_file() and not card_file.is_symlink():
        text, source = card_file.read_text(encoding="utf-8", errors="replace"), "CARD.md"
    elif selection and nm.safe_agent(selection.get("agent")) == agent and isinstance(selection.get("card"), str) and selection["card"].strip():
        text, source = selection["card"], "account card cached by load agent"
    else:
        return (f"(No identity card yet for {agent}: put it in {card_file.as_posix()} or run `load agent {agent}`.)", "missing")
    text = nm.redact(text).strip()
    if nm.tokens(text) > CARD_TOKEN_CAP:
        text = text[: CARD_TOKEN_CAP * 4 - 60].rstrip() + "\n(card cut at the 1,200-token boot limit)"
    return text, source


def boot_text(agent: str | None, selection: dict | None, exclude_session: str | None = None,
              include_checkpoint: bool | None = None) -> str:
    if not agent:
        return NO_AGENT
    nb = nm.agent_dir(agent)
    card, _ = load_card(agent, selection)
    footer = ("Recall: search your notebook with guth_recall (keyword + vectors, date range) before ever saying you don't remember, "
              "and open the transcript passage before answering. End each reply with a `Note:` line (1-3 sentences) for your work book. "
              f"Notebook: {nb.as_posix()}")
    title = "" if card.lstrip().startswith("# ") else f"# {agent}: identity card\n"
    head = MARKER.format(agent=agent) + "\n" + title + f"{card}\n\n{footer}\n"
    budget = min(CATCHUP_TOKEN_CAP, BOOT_TOKEN_CAP - nm.tokens(head) - 4)
    tail = nm.catchup(nb, agent, budget, nm.current_session_id(exclude_session), include_checkpoint) if budget > 60 else ""
    text = head + "\n" + tail if tail else head
    if nm.tokens(text) > BOOT_TOKEN_CAP:
        text = text[: BOOT_TOKEN_CAP * 4 - 4]
    return text


# ---------------------------------------------------------------- hooks

def _payload() -> dict:
    try:
        raw = sys.stdin.buffer.read().decode("utf-8-sig", errors="replace")
        value = json.loads(raw) if raw.strip() else {}
        return value if isinstance(value, dict) else {}
    except (OSError, ValueError):
        return {}


def _claude_roots() -> list[Path]:
    roots = []
    if os.environ.get("CLAUDE_CONFIG_DIR"):
        roots.append(Path(os.environ["CLAUDE_CONFIG_DIR"]) / "projects")
    roots.append(Path.home() / ".claude" / "projects")
    return [r.resolve() for r in roots]


def _source_allowed(path: Path, roots: list[Path]) -> bool:
    try:
        real = path.resolve()
    except OSError:
        return False
    return real.suffix == ".jsonl" and real.is_file() and any(str(real).lower().startswith(str(r).lower() + os.sep) for r in roots)


def hook_start(payload: dict) -> None:
    agent, sel = selected_agent()
    text = boot_text(agent, sel, payload.get("session_id"))
    sys.stdout.write(json.dumps({"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": text}}, ensure_ascii=False) + "\n")


def record_events(nb: Path, agent: str, runtime: str, res: dict, receipts: bool) -> None:
    events = res.get("events") or []
    if receipts:
        for rec in nm.receipts_from_codex(events, agent, res["sessionId"]):
            nm.write_receipt(nb, rec)
    nm.write_book(nb, nm.book_blocks(events, runtime, res["sessionId"]))


def hook_stop(payload: dict, budget_s: float = 12.0) -> dict:
    agent, _ = selected_agent()
    if not agent:
        return {"skipped": "no agent selected"}
    nb = nm.ensure_layout(nm.agent_dir(agent))
    out = {"agent": agent, "written": []}
    try:
        transcript = payload.get("transcript_path")
        if isinstance(transcript, str) and transcript and _source_allowed(Path(transcript), _claude_roots()):
            path = Path(transcript)
            owner = os.environ.get("GUTH_OWNER_NAME", "Owner")
            res = nm.convert_session(nb, agent, path, "claude", owner)
            record_events(nb, agent, "claude", res, receipts=False)
            out["written"] += res["written"]
            out["checkpoint"] = refresh_checkpoint(nb, agent)
            sub_dir = path.parent / path.stem / "subagents"
            for sub in sorted(sub_dir.glob("*.jsonl")) if sub_dir.is_dir() else []:
                try:
                    out["written"] += nm.convert_session(nb, agent, sub, "claude-sub", owner)["written"]
                except (OSError, ValueError) as exc:
                    nm.log(nb, f"subagent {sub.name[:60]}: {type(exc).__name__}")
        elif transcript:
            out["refused"] = "transcript path is not a Claude Code session file"
    except (OSError, ValueError, nm.RedactionUnavailable) as exc:
        nm.log(nb, f"stop: {type(exc).__name__}: {exc}")
    out["ingest"] = nm.ingest(nb, budget_s)
    return out


def refresh_checkpoint(nb: Path, agent: str) -> dict:
    """Rewrite the working-memory checkpoint from the work book after a turn (deterministic, no model call, never raises)."""
    try:
        return nm.write_checkpoint(nb, agent)
    except Exception as exc:  # noqa: BLE001  a checkpoint never fails the hook
        nm.log(nb, f"checkpoint: {type(exc).__name__}")
        return {"error": type(exc).__name__}


def hook_receipt(payload: dict) -> None:
    agent, _ = selected_agent()
    if not agent:
        return
    nb = nm.agent_dir(agent)
    nm.write_receipt(nb, nm.receipt_from_claude(payload, agent))


# ---------------------------------------------------------------- Codex no-hook path

def codex_sessions_root() -> Path:
    home = os.environ.get("CODEX_HOME", "").strip()
    return (Path(home) if home and Path(home).is_absolute() else Path.home() / ".codex") / "sessions"


HEAD_LIMIT = 2 << 20
AGENTS_MD = re.compile(r"^# AGENTS\.md instructions for ")
CARD_URI = re.compile(r"agent://guth/([A-Za-z0-9_\-]{1,64})")
SCAN_INDEX = "codex-scan.json"
SCAN_LOCK = "codex-scan.lock"
SCAN_LOCK_STALE_S = 15 * 60
SCAN_MAX_SECONDS = 120.0


def scan_agents(cli: str | None = None) -> dict[str, str]:
    """Agents whose OWN Codex boot (their AGENTS.md card, `agent://guth/<name>`) may attribute a thread to them, lowercased name ->
    notebook name. From --agents, else `codex_scan.agents` in the owner-local config. Empty by default: then only threads that ran
    the guth-start boot command (the marker) are recorded."""
    names = cli.split(",") if cli else (nm.owner_config().get("codex_scan") or {}).get("agents") or []
    out = {}
    for n in names if isinstance(names, list) else []:
        safe = nm.safe_agent(str(n).strip())
        if safe:
            out[safe.lower()] = safe
    return out


def codex_head(path: Path, allow: dict[str, str] | None = None, limit: int = HEAD_LIMIT) -> dict:
    """Session meta plus the agent: named by the boot marker in a tool OUTPUT (the guth-start catch-up command's result), else
    by the card URI inside the thread's own `# AGENTS.md instructions` message when that agent is allow-listed. Mentions of
    agents anywhere else (prompts, tool output) never attribute a thread."""
    info = {"sub": False, "reviewer": False, "agent": None, "id": None, "by": None}
    allow = allow or {}
    with open(path, "rb") as fh:
        data = fh.read(limit).decode("utf-8", "replace")
    card_agent, agents_md_seen = None, False
    for line in data.splitlines():
        try:
            r = json.loads(line)
        except ValueError:
            continue
        p = r.get("payload") if isinstance(r, dict) and isinstance(r.get("payload"), dict) else {}
        if r.get("type") == "session_meta":
            info["id"] = info["id"] or p.get("id")
            if p.get("thread_source") == "subagent" or p.get("parent_thread_id"):
                info["sub"] = True
        elif r.get("type") == "turn_context" and p.get("model") == "codex-auto-review":
            info["reviewer"] = True
        elif r.get("type") == "response_item" and p.get("type") in nm.CODEX_OUTPUTS and not info["agent"]:
            out = p.get("output")
            m = MARKER_RE.search(out if isinstance(out, str) else json.dumps(out, ensure_ascii=False))
            if m:
                info["agent"], info["by"] = nm.safe_agent(m.group(1)), "marker"
        elif (allow and not agents_md_seen and r.get("type") == "response_item" and p.get("type") == "message"
              and p.get("role") == "user"):
            text = nm._text_of(p.get("content"))
            if AGENTS_MD.match(text):
                agents_md_seen = True  # only the first AGENTS.md block (the thread's own working folder) counts
                m = CARD_URI.search(text)
                if m and m.group(1).lower() in allow:
                    card_agent = allow[m.group(1).lower()]
    if not info["agent"] and card_agent:
        info["agent"], info["by"] = card_agent, "agents-md"
    return info


def _scan_state_dir() -> Path:
    d = nm.notebook_root() / ".guth"
    d.mkdir(parents=True, exist_ok=True)
    gi = d / ".gitignore"
    if not gi.exists():
        gi.write_bytes(b"*\n")  # derived scan state, never synced
    return d


def _take_lock(d: Path) -> Path | None:
    lock = d / SCAN_LOCK
    for _ in range(2):
        try:
            fd = os.open(str(lock), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            os.write(fd, str(os.getpid()).encode())
            os.close(fd)
            return lock
        except FileExistsError:
            try:
                if time.time() - lock.stat().st_mtime > SCAN_LOCK_STALE_S:
                    lock.unlink()  # a scan that died long ago; take over
                    continue
            except OSError:
                pass
            return None
    return None


def scan_codex(hours: float = 72.0, one: Path | None = None, do_ingest: bool = True, budget_s: float = 12.0,
               agents: str | None = None, max_seconds: float = SCAN_MAX_SECONDS) -> dict:
    """Idempotent, resumable, bounded. Each rollout is read from its saved offset (convert_session), so a second pass writes
    nothing new; a per-root index skips files whose size has not changed and remembers which agent (if any) a thread belongs to;
    one lock per notebook root keeps two scans from running at once; the pass stops after `max_seconds` and the next one resumes."""
    started = time.monotonic()
    root = codex_sessions_root()
    allow = scan_agents(agents)
    summary = {"scanned": 0, "skipped_unchanged": 0, "agent_threads": 0, "events": 0, "receipts": 0, "files": [], "agents": [],
               "errors": 0, "complete": True, "remaining": 0, "allow": sorted(allow.values())}
    state = _scan_state_dir()
    lock = _take_lock(state)
    if lock is None:
        summary.update(complete=False, busy="another scan-codex is running")
        return summary
    try:
        index_path = state / SCAN_INDEX
        index = nm._read_json(index_path, None)
        sig = ",".join(sorted(allow))
        if not isinstance(index, dict) or index.get("v") != 1 or index.get("allow") != sig:
            index = {"v": 1, "allow": sig, "files": {}}  # a new allow-list re-decides every thread's agent
        seen = index["files"]
        if one is not None:
            files = [one]
        else:
            since = time.time() - hours * 3600
            files = []
            if root.is_dir():
                for p in root.glob("*/*/*/rollout-*.jsonl"):
                    try:
                        st = p.stat()
                    except OSError:
                        continue
                    if st.st_mtime >= since:
                        files.append((st.st_mtime, p))
            files = [p for _, p in sorted(files)]  # oldest first: an interrupted pass resumes where it stopped
        touched = set()
        for n, f in enumerate(files):
            if time.monotonic() - started >= max_seconds:
                summary["complete"], summary["remaining"] = False, len(files) - n
                break
            key = nm.hashlib.sha256(str(f).encode("utf-8")).hexdigest()[:20]  # no home path (user name) in the index
            try:
                size = f.stat().st_size
                prev = seen.get(key) or {}
                if one is None and prev.get("size") == size:
                    summary["skipped_unchanged"] += 1
                    continue
                summary["scanned"] += 1
                if "agent" in prev and (prev["agent"] or prev.get("final")):
                    h = {"agent": prev["agent"], "sub": prev.get("sub", False), "reviewer": False}
                else:
                    h = codex_head(f, allow)
                if h["reviewer"] or not h["agent"]:
                    # no agent: final once the whole head was read (a later boot command could still appear before that)
                    seen[key] = {"size": size, "agent": None, "final": h["reviewer"] or size >= HEAD_LIMIT}
                    continue
                summary["agent_threads"] += 1
                nb = nm.ensure_layout(nm.agent_dir(h["agent"]))
                runtime = "codex-sub" if h["sub"] else "codex"
                res = nm.convert_session(nb, h["agent"], f, runtime, os.environ.get("GUTH_OWNER_NAME", "Owner"))
                record_events(nb, h["agent"], runtime, res, receipts=True)
                summary["events"] += len(res["events"])
                summary["receipts"] += sum(1 for e in res["events"] if e["kind"] == "tool" and "input_digest" in e)
                summary["files"] += res["written"]
                if res["events"]:
                    touched.add(h["agent"])
                seen[key] = {"size": size, "agent": h["agent"], "sub": h["sub"], "by": h.get("by")}
            except (OSError, ValueError, nm.RedactionUnavailable) as exc:
                summary["errors"] += 1
                sys.stderr.write(f"scan {f.name[:60]}: {type(exc).__name__}\n")
            finally:
                if n % 20 == 19:
                    nm._write_json(index_path, index)  # resumable: progress survives a killed pass
        index["lastScan"] = dt.datetime.now().astimezone().isoformat(timespec="seconds")
        nm._write_json(index_path, index)
        summary["agents"] = sorted(touched)
        summary["checkpoints"] = {a: refresh_checkpoint(nm.agent_dir(a), a) for a in sorted(touched)}
        if do_ingest:
            summary["ingest"] = {a: nm.ingest(nm.agent_dir(a), budget_s) for a in sorted(touched)}
    finally:
        try:
            lock.unlink()
        except OSError:
            pass
    summary["seconds"] = round(time.monotonic() - started, 2)
    return summary


def spawn_background_scan() -> bool:
    """Start one detached, bounded scan-codex (used by `catchup --scan`, the Codex boot). At most one per 15 minutes; never waits."""
    import subprocess
    try:
        stamp = _scan_state_dir() / "codex-scan.spawned"
        if stamp.exists() and time.time() - stamp.stat().st_mtime < SCAN_LOCK_STALE_S:
            return False
        if not codex_sessions_root().is_dir():
            return False
        stamp.write_text(str(int(time.time())), encoding="utf-8")
        args = [sys.executable, str(HERE / "guth_boot.py"), "scan-codex", "--hours", "72", "--max-seconds", "90"]
        kw = {"stdin": subprocess.DEVNULL, "stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL, "close_fds": True}
        if os.name == "nt":
            kw["creationflags"] = 0x00000008 | 0x00000200 | 0x08000000  # DETACHED_PROCESS | NEW_PROCESS_GROUP | NO_WINDOW
        else:
            kw["start_new_session"] = True
        subprocess.Popen(args, **kw)
        return True
    except OSError:
        return False


def schedule_hint() -> str:
    """The command an owner can register to run the scanner every 15 minutes. Printed only; the plugin registers nothing."""
    me = f'"{sys.executable}" "{HERE / "guth_boot.py"}" scan-codex --max-seconds 300'
    if os.name == "nt":
        return f'schtasks /Create /SC MINUTE /MO 15 /TN "Guth Codex scan" /TR "{me.replace(chr(34), chr(92) + chr(34))}"'
    return f"*/15 * * * * {me} >/dev/null 2>&1   # crontab -e"


# ---------------------------------------------------------------- local card and recall (served by the shared account MCP as guth_card / guth_recall)

DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def local_card() -> dict:
    agent, sel = selected_agent()
    if not agent:
        return {"state": "NO_AGENT", "detail": NO_AGENT}
    card, source = load_card(agent, sel)
    return {"agent": agent, "card": card, "source": source, "notebook": nm.agent_dir(agent).as_posix()}


def recall(args: dict) -> dict:
    """Search (or open) the selected agent's own local notebook: BM25 first, vectors re-rank when the engine is up. The reply says
    its `mode`, why it is `degraded`, and `abstain` when nothing in the notebook matches (see notebook_memory.search)."""
    agent, _ = selected_agent()
    if not agent:
        return {"state": "NO_AGENT", "detail": NO_AGENT}
    nb = nm.agent_dir(agent)
    if isinstance(args.get("open"), dict):
        o = args["open"]
        return nm.open_passage(nb, str(o.get("file", "")), int(o.get("line", 1)))
    for k in ("from", "to"):
        if args.get(k) is not None and not (isinstance(args[k], str) and DATE_RE.match(args[k])):
            raise ValueError(f"{k} must be YYYY-MM-DD")
    query = args.get("query")
    if not isinstance(query, str) or not query.strip() or len(query) > 500:
        raise ValueError("query must be 1-500 characters")
    limit = args.get("limit", 8)
    if not isinstance(limit, int) or isinstance(limit, bool):
        raise ValueError("limit must be an integer")
    return nm.search(nb, query, limit, args.get("from"), args.get("to"))


# ---------------------------------------------------------------- whoami and doctor (read-only diagnostics)

FLEET_IDENTITY_FILE = "fleet-identity.json"
CARD_FLEET = re.compile(r"Fleet connection is `([^`]+)`(?:\s*\(handle `([^`]+)`\))?")
CARD_VERSION = re.compile(r"\bversion ([0-9a-f]{12})\b")
RUNTIME_ONLY = re.compile(r"(?i)\b(Claude Code|Codex)[- ]only\b|\bonly (?:in|for) (Claude Code|Codex)\b")
TOML_TABLE = re.compile(r'^\s*\[([^\]]+)\]\s*$')
SCRIPT_PATH = re.compile(r'"([^"]+\.(?:py|mjs|cjs|js|ps1|cmd|bat|sh))"|((?:[A-Za-z]:)?[\\/][^\s"\']+\.(?:py|mjs|cjs|js|ps1|cmd|bat|sh))\b')
HOOK_ROLES = {"SessionStart": "identity card + catch-up (checkpoint + earlier exchanges)", "PostToolUse": "one receipt per tool call",
              "Stop": "redacted transcript, work book, recall ingest, checkpoint refresh"}


def detect_runtime() -> str:
    if os.environ.get("CODEX_THREAD_ID") or os.environ.get("CODEX_SANDBOX") or os.environ.get("CODEX_MANAGED_BY_NPM"):
        return "codex"
    if os.environ.get("CLAUDECODE") or os.environ.get("CLAUDE_CODE_SESSION_ID") or os.environ.get("CLAUDE_PLUGIN_ROOT"):
        return "claude-code"
    return "unknown"


def _home_safe(path) -> str:
    """A path for a report: the user's home folder shown as ~ (no user name)."""
    s = str(path).replace("\\", "/")
    home = str(Path.home()).replace("\\", "/")
    return "~" + s[len(home):] if s.lower().startswith(home.lower()) else s


def _codex_home() -> Path:
    home = os.environ.get("CODEX_HOME", "").strip()
    return Path(home) if home and Path(home).is_absolute() else Path.home() / ".codex"


def _claude_home() -> Path:
    d = os.environ.get("CLAUDE_CONFIG_DIR", "").strip()
    return Path(d) if d and Path(d).is_absolute() else Path.home() / ".claude"


def _toml_tables(path: Path) -> dict[str, dict]:
    """Table names and their `enabled` flag only: never any value (a config can hold tokens)."""
    out, cur = {}, None
    try:
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return out
    for ln in lines:
        m = TOML_TABLE.match(ln)
        if m:
            cur = m.group(1).strip()
            out[cur] = {"enabled": True}
        elif cur and re.match(r"^\s*enabled\s*=\s*false\b", ln):
            out[cur]["enabled"] = False
    return out


def _json_keys(path: Path, key: str) -> list[str]:
    try:
        v = json.loads(path.read_text(encoding="utf-8"))
        v = v.get(key) if isinstance(v, dict) else None
        return sorted(v) if isinstance(v, dict) else []
    except (OSError, ValueError):
        return []


def runtime_servers(runtime: str) -> list[dict]:
    """MCP servers this runtime will expose, by name only, with the tool prefix a model sees."""
    root, out = HERE.parent, []
    plugin = root.name
    if runtime == "codex":
        for src, path in (("user config", _codex_home() / "config.toml"), ("project config", Path.cwd() / ".codex" / "config.toml")):
            tables = _toml_tables(path)
            for t, meta in tables.items():
                m = re.fullmatch(r'mcp_servers\.("?)([^".]+)\1', t)
                if m:
                    out.append({"server": m.group(2), "source": src, "enabled": meta["enabled"], "tools": m.group(2).replace("-", "_") + "_*"})
        for name in _json_keys(root / "mcp.json", "mcpServers"):
            out.append({"server": name, "source": f"plugin {plugin}", "enabled": True, "tools": name.replace("-", "_") + "_*"})
    else:
        for name in _json_keys(root / ".mcp.json", "mcpServers"):
            out.append({"server": name, "source": f"plugin {plugin}", "enabled": True, "tools": f"mcp__plugin_{plugin}_{name}__*"})
        for src, path in (("project .mcp.json", Path.cwd() / ".mcp.json"), ("user ~/.claude.json", Path.home() / ".claude.json")):
            for name in _json_keys(path, "mcpServers"):
                out.append({"server": name, "source": src, "enabled": True, "tools": f"mcp__{name}__*"})
    return out


def _cwd_card_agent() -> str | None:
    """The agent named by the working folder's own boot file (AGENTS.md for Codex, CLAUDE.md/CARD.md for Claude Code)."""
    for name in ("AGENTS.md", "CARD.md", "CLAUDE.md"):
        p = Path.cwd() / name
        if p.is_file():
            try:
                m = CARD_URI.search(p.read_text(encoding="utf-8", errors="replace")[:20000])
            except OSError:
                continue
            if m:
                return m.group(1).lower()
    return None


def _remembered_fleet(runtime: str) -> dict | None:
    base = account_dir()
    p = base / FLEET_IDENTITY_FILE if base else None
    try:
        v = json.loads(p.read_text(encoding="utf-8")) if p and p.is_file() and not p.is_symlink() else None
    except (OSError, ValueError):
        return None
    if not isinstance(v, dict) or v.get("schema") != "guth.fleet_identity.v1":
        return None
    row = (v.get("runtimes") or {}).get(runtime)
    return row if isinstance(row, dict) else None


def _parse_fleet_status(raw: str) -> dict | None:
    """Handle and name from the JSON a `guth_fleet_status` call returned (its `identity` block). IDs are not kept."""
    try:
        v = json.loads(raw)
    except ValueError:
        return None
    if isinstance(v, dict) and isinstance(v.get("structuredContent"), dict):
        v = v["structuredContent"]
    ident = v.get("identity") if isinstance(v, dict) and isinstance(v.get("identity"), dict) else v
    handle = ident.get("handle") if isinstance(ident, dict) else None
    if not isinstance(handle, str) or not re.fullmatch(r"[A-Za-z0-9_.\-]{1,64}", handle):
        return None
    name = ident.get("name") if isinstance(ident.get("name"), str) else None
    return {"handle": handle.lower(), "name": (name or "")[:64]}


def whoami(fleet_status: str | None = None, remember: bool = False) -> dict:
    """Who this session is, who the card says it is, and who the hosted Fleet connector signs as; warnings when they differ.
    The hosted connector's OAuth grant is held by the host app, so the Fleet identity comes from a `guth_fleet_status` reply
    the agent passes in (or one remembered from earlier). Never reads or prints a key, token or cookie."""
    runtime = detect_runtime()
    agent, _ = selected_agent()
    env_uri = os.environ.get("GUTH_AGENT_URI", "").strip()
    m = re.fullmatch(r"agent://guth/([a-z][a-z0-9-]{0,31})", env_uri)
    candidates = {"plugin selection (GUTH_AGENT_NAME / load agent)": agent.lower() if agent else None,
                  "GUTH_AGENT_URI": m.group(1) if m else (env_uri or None),
                  "working folder boot file": _cwd_card_agent()}
    named = {k: v for k, v in candidates.items() if v}
    me = (agent.lower() if agent else None) or next(iter(named.values()), None)
    out = {"runtime": runtime, "agent_uri": f"agent://guth/{me}" if me else None, "agent_sources": candidates, "warnings": []}
    w = out["warnings"]
    if not me:
        w.append("No agent identity: say `load agent <name>` or set GUTH_AGENT_NAME; do not sign anything on Fleet.")
    if len(set(named.values())) > 1:
        w.append("Identity sources disagree: " + ", ".join(f"{k} = {v}" for k, v in named.items()) + ". Fix before using Fleet.")
    card_conn = card_handle = None
    if me:
        card = nm.agent_dir(me if not agent else agent) / "CARD.md"
        text = card.read_text(encoding="utf-8", errors="replace") if card.is_file() else ""
        cm = CARD_URI.search(text)
        fm = CARD_FLEET.search(text)
        card_conn, card_handle = (fm.group(1), fm.group(2)) if fm else (None, None)
        out["card"] = {"path": _home_safe(card), "uri": f"agent://guth/{cm.group(1).lower()}" if cm else None,
                       "fleet_connection": card_conn, "fleet_handle": card_handle}
        if cm and cm.group(1).lower() != me:
            w.append(f"The card names agent://guth/{cm.group(1).lower()} but this session is {out['agent_uri']}.")
    servers = runtime_servers(runtime)
    out["mcp_servers"] = servers
    fleet_servers = [s for s in servers if "fleet" in s["server"].lower()]
    if card_conn and not any(s["server"] == card_conn for s in servers):
        have = ", ".join(f"`{s['server']}` (tools {s['tools']})" for s in fleet_servers) or "no Fleet server"
        w.append(f"The card says the Fleet connection is `{card_conn}`, but this runtime has {have}. The card line is stale "
                 "or the connector is not installed here; the owner decides which.")
    fleet = _parse_fleet_status(fleet_status) if fleet_status else None
    if fleet_status and not fleet:
        w.append("--fleet-status was not a guth_fleet_status reply with identity.handle; nothing checked.")
    if fleet:
        fleet.update(source="guth_fleet_status passed in", checkedAt=dt.datetime.now().astimezone().isoformat(timespec="seconds"))
        if remember:
            _remember_fleet(runtime, fleet)
    else:
        fleet = _remembered_fleet(runtime)
        if fleet:
            fleet = dict(fleet, source="remembered from an earlier guth_fleet_status")
    out["fleet_identity"] = fleet or {"handle": None, "source": "unverified: call guth_fleet_status (hosted Fleet) and run "
                                                                 "`guth_boot.py whoami --fleet-status -` with its JSON on stdin"}
    expected = (card_handle or me or "").lower()
    if fleet and expected and fleet["handle"] != expected:
        w.append(f"MISMATCH: the hosted Fleet connector signs as `{fleet['handle']}`, not `{expected}`. Anything posted, claimed or "
                 f"sent through it is attributed to {fleet['handle']}. Use no Fleet write tools; the owner reconnects the Fleet "
                 f"connector in this runtime and picks {expected} at sign-in.")
    out["ok"] = not w
    return out


def _remember_fleet(runtime: str, fleet: dict) -> None:
    base = account_dir()
    if not base:
        return
    p = base / FLEET_IDENTITY_FILE
    if p.is_symlink():
        return
    try:
        v = json.loads(p.read_text(encoding="utf-8")) if p.is_file() else {}
    except (OSError, ValueError):
        v = {}
    if not isinstance(v, dict) or v.get("schema") != "guth.fleet_identity.v1":
        v = {"schema": "guth.fleet_identity.v1", "runtimes": {}}
    v.setdefault("runtimes", {})[runtime] = {k: fleet[k] for k in ("handle", "name", "checkedAt")}
    base.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(p.name + ".tmp")
    tmp.write_bytes((json.dumps(v, indent=2) + "\n").encode("utf-8"))
    os.replace(tmp, p)


def _check_hook_commands(hooks: dict, expand: dict[str, str]) -> list[dict]:
    rows = []
    for event, groups in (hooks or {}).items():
        for g in groups if isinstance(groups, list) else []:
            for h in (g.get("hooks") or []) if isinstance(g, dict) else []:
                cmd = h.get("command") if isinstance(h, dict) else None
                if not isinstance(cmd, str):
                    continue
                for k, v in expand.items():
                    cmd = cmd.replace("${" + k + "}", v).replace("$" + k, v)
                missing = []
                for a, b in SCRIPT_PATH.findall(cmd):
                    path = a or b
                    if "${" in path or "%" in path:
                        continue
                    if not Path(path).is_file():
                        missing.append(_home_safe(path))
                rows.append({"event": event, "ok": not missing, "missing": missing, "does": HOOK_ROLES.get(event, "")})
    return rows


def _hooks_file(path: Path, expand: dict[str, str], key: str = "hooks") -> dict:
    if not path.is_file():
        return {"file": _home_safe(path), "present": False}
    try:
        hooks = (json.loads(path.read_text(encoding="utf-8")) or {}).get(key) or {}
    except (OSError, ValueError):
        return {"file": _home_safe(path), "present": True, "ok": False, "error": "not valid JSON"}
    rows = _check_hook_commands(hooks, expand)
    return {"file": _home_safe(path), "present": True, "events": sorted(hooks), "empty": not hooks,
            "ok": all(r["ok"] for r in rows), "commands": rows}


def _scheduled_scan() -> str:
    if os.name != "nt":
        return "unknown (check your crontab for scan-codex)"
    import subprocess
    try:
        r = subprocess.run(["schtasks", "/Query", "/TN", "Guth Codex scan"], capture_output=True, timeout=5)
        return "registered" if r.returncode == 0 else "not registered"
    except (OSError, subprocess.SubprocessError):
        return "unknown"


def _newest_version_dirs(plugin_dir: Path) -> list[Path]:
    vers = [d for d in plugin_dir.iterdir() if d.is_dir() and not d.name.startswith((".", "plugin-backup"))] if plugin_dir.is_dir() else []
    return sorted(vers, key=lambda d: d.stat().st_mtime, reverse=True)[:1]


def _skill_roots(runtime: str) -> list[tuple[str, Path]]:
    roots = []
    if runtime == "codex":
        home = _codex_home()
        roots += [("user skills", home / "skills"), ("project skills", Path.cwd() / ".codex" / "skills")]
        cache = home / "plugins" / "cache"
    else:
        home = _claude_home()
        roots += [("user skills", home / "skills"), ("project skills", Path.cwd() / ".claude" / "skills")]
        cache = home / "plugins" / "cache"
    if cache.is_dir():
        for market in sorted(d for d in cache.iterdir() if d.is_dir() and not d.name.startswith(".")):
            for plugin in sorted(d for d in market.iterdir() if d.is_dir() and not d.name.startswith((".", "plugin-backup"))):
                for ver in _newest_version_dirs(plugin):
                    roots.append((f"plugin {plugin.name}@{market.name} {ver.name}", ver / "skills"))
    here = HERE.parent / "skills"
    installed = any(label.startswith(f"plugin {HERE.parent.name}@") for label, _ in roots)   # an uninstalled copy of an installed plugin is not a duplicate
    if not installed and not any(here.resolve() == r.resolve() for _, r in roots if r.exists()):
        roots.append((f"this plugin ({HERE.parent.name})", here))
    return roots


def _skill_name(skill_md: Path) -> str:
    try:
        head = skill_md.read_text(encoding="utf-8", errors="replace")[:2000]
    except OSError:
        return skill_md.parent.name
    m = re.search(r"(?m)^name:\s*\"?([^\"\n]+?)\"?\s*$", head)
    return (m.group(1) if m else skill_md.parent.name).strip()


def duplicate_skills(runtime: str, limit: int = 3000) -> dict:
    where: dict[str, list[str]] = {}
    count = 0
    for label, root in _skill_roots(runtime):
        if not root.is_dir():
            continue
        for md in sorted(root.glob("*/SKILL.md")):
            count += 1
            if count > limit:
                break
            where.setdefault(_skill_name(md), []).append(label)
    dups = {k: v for k, v in sorted(where.items()) if len(v) > 1}
    return {"skills_seen": min(count, limit), "duplicates": dups}


def _skill_description_tokens(root: Path) -> int:
    total = 0
    for md in (root / "skills").glob("*/SKILL.md"):
        head = md.read_text(encoding="utf-8", errors="replace")[:3000]
        m = re.search(r"(?m)^description:[ \t]*(.+)$", head)
        total += nm.tokens(md.parent.name + " " + (m.group(1) if m else ""))
    return total


def doctor() -> dict:
    """Read-only health report: per runtime what runs by itself and what needs the scheduled scan, hook paths, stale cards,
    duplicate skills and the token footprint. Writes nothing."""
    runtime = detect_runtime()
    root = HERE.parent
    agent, sel = selected_agent()
    warnings: list[str] = []
    expand = {"CLAUDE_PLUGIN_ROOT": str(root), "CLAUDE_PROJECT_DIR": str(Path.cwd())}
    plugin_hooks = _hooks_file(root / "hooks" / "hooks.json", expand)
    codex_hooks = [_hooks_file(_codex_home() / "hooks.json", expand), _hooks_file(Path.cwd() / ".codex" / "hooks.json", expand)]
    claude_hooks = [_hooks_file(_claude_home() / "settings.json", expand), _hooks_file(Path.cwd() / ".claude" / "settings.json", expand)]
    auto = [f"{r['event']}: {r['does']}" for r in plugin_hooks.get("commands", []) if r["ok"]]
    scan_index = nm.notebook_root() / ".guth" / SCAN_INDEX
    last_scan = None
    try:
        last_scan = json.loads(scan_index.read_text(encoding="utf-8")).get("lastScan") if scan_index.is_file() else None
    except (OSError, ValueError):
        pass
    scan_age_h = None
    if last_scan:
        try:
            scan_age_h = round((dt.datetime.now().astimezone() - dt.datetime.fromisoformat(last_scan)).total_seconds() / 3600, 1)
        except ValueError:
            pass
    runtimes = {
        "claude-code": {"automatic": auto if plugin_hooks.get("present") else [],
                        "note": "hooks ship in the Claude Code pack only" if not plugin_hooks.get("present") else "",
                        "needs_scheduled_scan": []},
        "codex": {"automatic": [], "note": "Codex plugins ship no hooks: empty hook maps are expected, not broken.",
                  "first_turn": "guth-start skill: the agent runs `boot/guth_boot.py catchup --scan` once",
                  "needs_scheduled_scan": ["transcripts", "work book", "receipts (origin rebuilt)", "recall ingest", "checkpoint refresh"],
                  "scheduled_scan": _scheduled_scan() if runtime == "codex" else "not checked (not in Codex)",
                  "last_scan": last_scan, "last_scan_age_hours": scan_age_h},
    }
    if runtime == "codex" and (scan_age_h is None or scan_age_h > 1):
        warnings.append("Codex recording is stale: no scan-codex in the last hour. Register one (`scan-codex --print-schedule`).")
    for h in [plugin_hooks] + codex_hooks + claude_hooks:
        for r in h.get("commands", []):
            if not r["ok"]:
                warnings.append(f"Broken hook path in {h['file']} ({r['event']}): " + ", ".join(r["missing"]))
        if h.get("present") and h.get("ok") is False and h.get("error"):
            warnings.append(f"{h['file']}: {h['error']}")
    cards = []
    if agent:
        nb = nm.agent_dir(agent)
        card, src = load_card(agent, sel)
        info = {"agent": agent, "source": src, "tokens": nm.tokens(card), "cap": 1400}
        card_file = nb / "CARD.md"
        text = card_file.read_text(encoding="utf-8", errors="replace") if card_file.is_file() else card
        only = RUNTIME_ONLY.search(text)
        if only:
            named = (only.group(1) or only.group(2)).lower().replace(" ", "-")
            info["runtime_only"] = named
            if runtime != "unknown" and named != runtime:
                warnings.append(f"Stale card: it says {only.group(0)!r} but this is {runtime}.")
        if info["tokens"] >= 1400:
            warnings.append(f"Card is {info['tokens']} tokens (cap 1,400).")
        src_md = nb / "CARD.src.md"
        if card_file.is_file() and src_md.is_file() and src_md.stat().st_mtime > card_file.stat().st_mtime + 1:
            warnings.append("CARD.src.md is newer than CARD.md: the card was edited but not rebuilt.")
        ver = CARD_VERSION.search(text[:400])
        info["version"] = ver.group(1) if ver else None
        for copy in {Path.cwd() / "AGENTS.md", nb / "AGENTS.md"}:
            if ver and copy.is_file():
                cv = CARD_VERSION.search(copy.read_text(encoding="utf-8", errors="replace")[:20000])
                if cv and cv.group(1) != ver.group(1):
                    warnings.append(f"{_home_safe(copy)} holds card version {cv.group(1)}, CARD.md is {ver.group(1)}: recopy the card.")
        cards.append(info)
        ident = whoami()
        warnings += [x for x in ident["warnings"] if x not in warnings]
    else:
        warnings.append("No agent selected: nothing is loaded or recorded.")
    dups = duplicate_skills(runtime if runtime != "unknown" else "claude-code")
    if dups["duplicates"]:
        warnings.append(f"{len(dups['duplicates'])} skill name(s) installed more than once: " + ", ".join(list(dups["duplicates"])[:8]))
    footprint = {"skill_descriptions_tokens": _skill_description_tokens(root), "caps": {"card": 1400, "catchup": CATCHUP_TOKEN_CAP, "boot": BOOT_TOKEN_CAP}}
    if agent:
        nb = nm.agent_dir(agent)
        text = boot_text(agent, sel)
        card, _ = load_card(agent, sel)
        note = nm.current_note(nb)
        footprint.update(card_tokens=nm.tokens(card), boot_tokens=nm.tokens(text),
                         catchup_tokens=nm.tokens(text.split("CATCH-UP for", 1)[1]) if "CATCH-UP for" in text else 0,
                         checkpoint_note=({"path": note["rel"], "tokens": nm.tokens(note["text"])} if note else None),
                         settings=nm.boot_settings())
    return {"version": VERSION, "runtime": runtime, "plugin_root": _home_safe(root), "agent": agent, "runtimes": runtimes,
            "hooks": {"plugin": plugin_hooks, "codex": codex_hooks, "claude-code": claude_hooks}, "cards": cards,
            "skills": dups, "tokens": footprint, "warnings": warnings, "ok": not warnings}


# ---------------------------------------------------------------- CLI

def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="guth_boot")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("hook-start", "hook-stop", "hook-receipt"):
        sub.add_parser(name)
    c = sub.add_parser("catchup")
    c.add_argument("--tokens", action="store_true")
    c.add_argument("--scan", action="store_true", help="also start one detached, bounded scan-codex in the background")
    c.add_argument("--no-checkpoint", action="store_true", help="leave the working-memory checkpoint out (benchmark baseline)")
    k = sub.add_parser("checkpoint", help="print or refresh the working-memory checkpoint from the work book (no model call)")
    k.add_argument("--write", action="store_true", help="write it (checkpoints/current.md, or current.auto.md beside a hand-written note)")
    k.add_argument("--out", type=Path, help="write to this absolute file instead (dry runs)")
    k.add_argument("--max-tokens", type=int, help="override checkpoint.max_tokens (200..1,000)")
    k.add_argument("--tokens", action="store_true")
    w = sub.add_parser("whoami", help="agent URI, card identity and the Fleet identity the connector signs as, with mismatch warnings")
    w.add_argument("--fleet-status", help="a guth_fleet_status reply (JSON), or - to read it from stdin")
    w.add_argument("--remember", action="store_true", help="keep the Fleet handle (no ids) for later whoami/doctor runs")
    sub.add_parser("doctor", help="read-only: what runs by itself per runtime, hook paths, stale cards, duplicate skills, tokens")
    s = sub.add_parser("scan-codex")
    s.add_argument("--hours", type=float, default=72.0)
    s.add_argument("--file", type=Path)
    s.add_argument("--no-ingest", action="store_true")
    s.add_argument("--agents", help="comma list of agents whose own AGENTS.md card may attribute a thread (default: owner config)")
    s.add_argument("--max-seconds", type=float, default=SCAN_MAX_SECONDS)
    s.add_argument("--notebook-root", type=Path, help="write here instead of the configured notebook root (dry runs)")
    s.add_argument("--print-schedule", action="store_true", help="print a scheduled-task command for this scanner and exit")
    q = sub.add_parser("search")
    q.add_argument("query")
    q.add_argument("--from", dest="date_from")
    q.add_argument("--to", dest="date_to")
    q.add_argument("--limit", type=int, default=8)
    sub.add_parser("ingest")
    a = ap.parse_args(argv)
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass
    hook = a.cmd.startswith("hook-")
    try:
        if a.cmd == "hook-start":
            hook_start(_payload())
        elif a.cmd == "hook-stop":
            hook_stop(_payload())
        elif a.cmd == "hook-receipt":
            hook_receipt(_payload())
        elif a.cmd == "catchup":
            agent, sel = selected_agent()
            text = boot_text(agent, sel, include_checkpoint=False if a.no_checkpoint else None)
            print(text)
            if a.tokens:
                print(f"\n[{len(text)} characters, ~{nm.tokens(text)} tokens (chars/4)]")
            if a.scan:
                sys.stdout.flush()
                spawn_background_scan()
        elif a.cmd == "checkpoint":
            agent, _ = selected_agent()
            if not agent:
                print(json.dumps({"state": "NO_AGENT"}))
                return 0
            nb = nm.agent_dir(agent)
            if a.out is not None and not a.out.is_absolute():
                raise ValueError("--out must be absolute")
            if a.write or a.out is not None:
                print(json.dumps(nm.write_checkpoint(nb if a.out is not None else nm.ensure_layout(nb), agent, a.out, a.max_tokens)))
            else:
                text = nm.checkpoint_text(nb, agent, a.max_tokens)
                print(text)
                if a.tokens:
                    print(f"[{len(text)} characters, ~{nm.tokens(text)} tokens (chars/4)]")
        elif a.cmd == "whoami":
            raw = sys.stdin.read() if a.fleet_status == "-" else a.fleet_status
            print(json.dumps(whoami(raw, a.remember), ensure_ascii=False, indent=1))
        elif a.cmd == "doctor":
            print(json.dumps(doctor(), ensure_ascii=False, indent=1))
        elif a.cmd == "scan-codex":
            if a.print_schedule:
                print(schedule_hint())
                return 0
            if a.notebook_root is not None:
                if not a.notebook_root.is_absolute():
                    raise ValueError("--notebook-root must be absolute")
                os.environ["GUTH_NOTEBOOK_ROOT"] = str(a.notebook_root)
            print(json.dumps(scan_codex(a.hours, a.file, not a.no_ingest, agents=a.agents, max_seconds=a.max_seconds)))
        elif a.cmd == "search":
            agent, _ = selected_agent()
            print(json.dumps(nm.search(nm.agent_dir(agent), a.query, a.limit, a.date_from, a.date_to) if agent else {"state": "NO_AGENT"}, ensure_ascii=False, indent=1))
        elif a.cmd == "ingest":
            agent, _ = selected_agent()
            print(json.dumps(nm.ingest(nm.ensure_layout(nm.agent_dir(agent))) if agent else {"state": "NO_AGENT"}))
    except Exception as exc:  # noqa: BLE001  a hook never fails the session
        if not hook:
            print(json.dumps({"ok": False, "error": type(exc).__name__}))
            return 1
        try:
            agent, _ = selected_agent()
            if agent:
                nm.log(nm.agent_dir(agent), f"{a.cmd}: {type(exc).__name__}: {exc}")
        except Exception:  # noqa: BLE001
            pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
