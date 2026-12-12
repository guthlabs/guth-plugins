"""Small read-only Guth account MCP shared by all 0.6 packs.

The owner session is loaded only inside this process. No tool returns the cookie,
account ID, or session-file contents. Private account APIs are explicitly allowlisted.
"""
from __future__ import annotations

import datetime
import json
import contextlib
import hashlib
import os
import re
import subprocess
import sys
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import HTTPRedirectHandler, Request, build_opener

HERE = Path(__file__).resolve().parent
AUTH_ORIGIN = "https://guthlabs.ai"
MAX_RESPONSE_BYTES = 128 * 1024
MAX_NOTEBOOK_DOCUMENT_RESPONSE_BYTES = 2 * 1024 * 1024
MAX_CARD_RESULT_BYTES = 6000  # a full boot card (1,200 tokens, ~4,800 characters) plus metadata and a short Git log
NOTEBOOK_PAGE_DEFAULT_CHARS = 8000
NOTEBOOK_PAGE_MAX_CHARS = 12000
NOTEBOOK_MAX_OFFSET = 2 * 1024 * 1024
UUID_RE = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[1-8][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$", re.I)
CURSOR_RE = re.compile(r"^[a-f0-9-]{36}:[a-f0-9-]{36}$")
SHA256_RE = re.compile(r"^[a-f0-9]{64}$")
SAFE_409_CODE_RE = re.compile(r"^(?:notebook_context|notebook_document)_[a-z0-9_]{1,48}$")


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def _safe_conflict_code(exc: HTTPError) -> str | None:
    """Expose only a bounded, namespaced upstream machine code, never error text."""
    try:
        raw = exc.read(4097)
        if len(raw) > 4096:
            return None
        value = json.loads(raw.decode("utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError, ValueError):
        return None
    if not isinstance(value, dict):
        return None
    error = value.get("error")
    candidates = [value.get("code"), value.get("errorCode"), error.get("code") if isinstance(error, dict) else error]
    for candidate in candidates:
        if isinstance(candidate, str) and SAFE_409_CODE_RE.fullmatch(candidate):
            return candidate
    return None


OPENER = build_opener(NoRedirect)


def account_client():
    config_path = _config_path()
    config = _read_config()
    HumanAuth, settings_for_config = _auth_module()
    auth = HumanAuth(settings_for_config(config))
    status = auth.status()
    if status.get("state") != "SIGNED_IN":
        raise RuntimeError("guth_account_signed_out" if status.get("state") == "SIGNED_OUT" else "guth_account_session_unavailable")
    return auth, status


def _auth_module():
    auth_root = str(HERE / "auth")
    if auth_root not in sys.path:
        sys.path.insert(0, auth_root)
    from human_auth import HumanAuth, settings_for_config
    return HumanAuth, settings_for_config


def _public_mcp():
    if str(HERE) not in sys.path:
        sys.path.insert(0, str(HERE))
    from public_mcp import PublicMCP
    return PublicMCP()


def _default_config_path() -> Path:
    local_app_data = os.environ.get("LOCALAPPDATA")
    if local_app_data and Path(local_app_data).is_absolute():
        base = Path(local_app_data)
    elif os.name == "nt":
        base = Path.home() / "AppData" / "Local"
    else:
        raise RuntimeError("shared_account_config_missing")
    return base / "Guth" / "account" / "config.json"


def _config_path() -> Path:
    configured = os.environ.get("GUTH_PLUGIN_CONFIG", "")
    path = Path(configured) if configured else _default_config_path()
    if not path.is_absolute():
        raise RuntimeError("shared_account_config_unavailable")
    return path


def _read_config() -> dict:
    path = _config_path()
    if not path.is_file() or path.is_symlink():
        raise RuntimeError("shared_account_config_missing")
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise RuntimeError("shared_account_config_invalid")
    return value


def _bootstrap_config_for_signin() -> Path:
    path = _config_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        system_root = os.environ.get("SystemRoot") or os.environ.get("WINDIR") or "C:/Windows"
        powershell = Path(system_root) / "System32" / "WindowsPowerShell" / "v1.0" / "powershell.exe"
        config = {"state_root": str(path.parent / "state"), "human_auth": {"powershell": str(powershell), "idle_seconds": 300}}
        try:
            with path.open("x", encoding="utf-8", newline="\n") as handle:
                json.dump(config, handle, indent=2)
                handle.write("\n")
        except FileExistsError:
            pass
    if path.is_symlink() or not path.is_file():
        raise RuntimeError("shared_account_config_unavailable")
    return path


@contextlib.contextmanager
def account_session():
    auth, initial_status = account_client()
    owner_id = initial_status.get("human_owner_id")
    if not isinstance(owner_id, str) or not UUID_RE.fullmatch(owner_id):
        raise RuntimeError("guth_account_signed_out")
    with auth.store.serialized():
        session = auth.store.load()
        if not isinstance(session, dict) or not isinstance(session.get("cookie"), str) or session.get("user_id") != owner_id:
            raise RuntimeError("guth_account_changed_during_request")
        try:
            response = auth._request("GET", "/api/auth/session", cookie=session["cookie"])
            verified = auth._verified_account(response, expected_user_id=owner_id)
        except Exception:
            raise RuntimeError("guth_account_session_unavailable") from None
        if response.cookie_deleted:
            raise RuntimeError("guth_account_session_unavailable")
        cookie = response.cookie or session["cookie"]
        if cookie != session["cookie"]:
            auth.store.save({"cookie": cookie, "user_id": verified["id"]})
        yield {"auth": auth, "cookie": cookie, "human_user_id": verified["id"]}


def account_get(path: str, params: dict[str, str] | None = None, *, notebook_context: str | None = None, session: dict | None = None):
    allowed = {
        "/api/workspace/existing-fleet/directory",
        "/api/workspace/existing-fleet/identity",
        "/api/workspace/existing-fleet/fleet-notebooks",
        "/api/workspace/existing-fleet/notebook-documents",
    }
    dynamic_doc = re.fullmatch(r"/api/workspace/existing-fleet/notebook-documents/([0-9a-f-]{36})", path, re.I)
    if path not in allowed and not (dynamic_doc and UUID_RE.fullmatch(dynamic_doc.group(1))):
        raise RuntimeError("account_route_not_allowed")
    params = params or {}
    if path.endswith("/directory"):
        if set(params) - {"limit", "cursor"} or ("limit" in params and params["limit"] != "50"):
            raise RuntimeError("agent_directory_query_invalid")
    elif path == "/api/workspace/existing-fleet/notebook-documents":
        allowed_query = {"account_id", "agent_id", "limit"}
        if set(params) - allowed_query or not {"account_id", "agent_id"} <= set(params):
            raise RuntimeError("account_query_invalid")
        if "limit" in params and (not params["limit"].isdigit() or not 1 <= int(params["limit"]) <= 100):
            raise RuntimeError("account_query_invalid")
    elif path.endswith("/identity") or path.endswith("/fleet-notebooks") or dynamic_doc:
        if set(params) != {"account_id", "agent_id"}:
            raise RuntimeError("account_query_invalid")
    if not isinstance(session, dict) or not isinstance(session.get("cookie"), str):
        raise RuntimeError("guth_account_session_not_pinned")
    query = ("?" + urlencode(params or {})) if params else ""
    headers = {"Accept": "application/json", "Cookie": "__Host-guth_session=" + session["cookie"]}
    if notebook_context:
        headers["X-Guth-Notebook-Context"] = notebook_context
    req = Request(AUTH_ORIGIN + path + query, method="GET", headers=headers)
    response_limit = MAX_NOTEBOOK_DOCUMENT_RESPONSE_BYTES if dynamic_doc else MAX_RESPONSE_BYTES
    try:
        with OPENER.open(req, timeout=12) as response:
            if response.status != 200 or response.geturl() != AUTH_ORIGIN + path + query:
                raise RuntimeError("account_api_unavailable")
            body = response.read(response_limit + 1)
    except HTTPError as exc:
        if exc.code == 409:
            safe_code = _safe_conflict_code(exc)
            if safe_code:
                raise RuntimeError("account_api_http_409_" + safe_code) from None
        raise RuntimeError("account_api_http_" + str(exc.code)) from None
    except (URLError, TimeoutError, OSError):
        raise RuntimeError("account_api_unavailable") from None
    if len(body) > response_limit:
        raise RuntimeError("account_api_response_too_large")
    try:
        value = json.loads(body.decode("utf-8"))
    except (UnicodeError, json.JSONDecodeError):
        raise RuntimeError("account_api_invalid_json") from None
    if not isinstance(value, dict):
        raise RuntimeError("account_api_invalid_response")
    return value


def _directory(session):
    rows = []
    cursor = None
    seen_agent_ids = set()
    for page in range(10):
        params = {"limit": "50"}
        if cursor is not None:
            if not isinstance(cursor, str) or not CURSOR_RE.fullmatch(cursor):
                raise RuntimeError("agent_directory_cursor_invalid")
            params["cursor"] = cursor
        value = account_get("/api/workspace/existing-fleet/directory", params, session=session)
        agents = value.get("agents")
        if not isinstance(agents, list) or len(agents) > 50:
            raise RuntimeError("agent_directory_invalid")
        for row in agents:
            if not isinstance(row, dict):
                raise RuntimeError("agent_directory_invalid")
            if not all(isinstance(row.get(k), str) and row[k] for k in ("accountId", "agentId", "displayName", "identityRevisionId")):
                raise RuntimeError("agent_directory_invalid")
            if not UUID_RE.fullmatch(row["accountId"]) or not UUID_RE.fullmatch(row["agentId"]):
                raise RuntimeError("agent_directory_invalid")
            if row["agentId"] in seen_agent_ids:
                raise RuntimeError("agent_directory_duplicate_entry")
            seen_agent_ids.add(row["agentId"])
            rows.append(row)
        next_cursor = value.get("nextCursor")
        if next_cursor is None:
            return rows
        if not isinstance(next_cursor, str) or not CURSOR_RE.fullmatch(next_cursor) or next_cursor == cursor:
            raise RuntimeError("agent_directory_cursor_invalid")
        if len(next_cursor) > 80:
            raise RuntimeError("agent_directory_cursor_invalid")
        cursor = next_cursor
    raise RuntimeError("agent_directory_page_limit_exceeded")


def _select_agent(requested: str, session):
    if not isinstance(requested, str) or not requested.strip() or len(requested) > 256:
        raise RuntimeError("agent_selector_invalid")
    rows = _directory(session)
    selector = requested.strip().casefold()
    matches = [r for r in rows if selector in {
        str(r.get("displayName", "")).casefold(),
        str(r.get("address", "")).casefold(),
        str(r.get("agentId", "")).casefold(),
    }]
    if not matches:
        raise RuntimeError("agent_not_authorized_or_not_found")
    if len(matches) != 1:
        raise RuntimeError("agent_selector_ambiguous")
    return matches[0]


def _identity(row, session):
    query = {"account_id": row["accountId"], "agent_id": row["agentId"]}
    data = account_get("/api/workspace/existing-fleet/identity", query, session=session)
    if data.get("schema") != "guth.agent.bootstrap.v1":
        raise RuntimeError("agent_identity_unavailable")
    context = data.get("context")
    identity = context.get("identity") if isinstance(context, dict) else None
    if not isinstance(context, dict) or not isinstance(identity, dict):
        raise RuntimeError("agent_identity_mismatch")
    if (context.get("accountId") != row["accountId"] or context.get("agentId") != row["agentId"]
            or context.get("humanUserId") != session.get("human_user_id")
            or context.get("identityRevisionId") != row["identityRevisionId"]
            or not isinstance(context.get("identityDigest"), str) or not SHA256_RE.fullmatch(context["identityDigest"])):
        raise RuntimeError("agent_identity_mismatch")
    if (identity.get("accountId") != row["accountId"] or identity.get("agentId") != row["agentId"]
            or identity.get("revisionId") != row["identityRevisionId"]
            or identity.get("generation") != row.get("generation")
            or identity.get("displayName") != row.get("displayName")):
        raise RuntimeError("agent_identity_mismatch")
    return data, identity


def _git_log(agent_id: str) -> tuple[list[str], str]:
    repo_map_text = os.environ.get("GUTH_AGENT_REPO_MAP", "")
    if not repo_map_text:
        return [], "NOT_CONFIGURED"
    repo_map_path = Path(repo_map_text)
    if not repo_map_path.is_absolute() or not repo_map_path.is_file() or repo_map_path.is_symlink():
        return [], "NOT_CONFIGURED"
    try:
        repo_map = json.loads(repo_map_path.read_text(encoding="utf-8"))
        repo_text = repo_map.get(agent_id)
        repo = Path(repo_text) if isinstance(repo_text, str) else None
        if repo is None or not repo.is_absolute() or not repo.is_dir():
            return [], "NOT_CONFIGURED"
        root = subprocess.run(["git", "-C", str(repo), "rev-parse", "--show-toplevel"], capture_output=True, text=True, timeout=3, check=True).stdout.strip()
        if Path(root).resolve() != repo.resolve():
            return [], "NOT_REPOSITORY_ROOT"
        raw = subprocess.run(["git", "-C", root, "log", "--since=48 hours ago", "--max-count=30", "--date=short", "--pretty=format:%h%x09%ad%x09%s"], capture_output=True, text=True, timeout=4, check=True).stdout
    except (OSError, subprocess.SubprocessError, ValueError, json.JSONDecodeError):
        return [], "UNAVAILABLE"
    lines = []
    for line in raw.splitlines():
        safe = line[:220]
        safe = _redactor()(safe)
        lines.append(safe)
    return lines[:30], "AVAILABLE"


def _truncate_utf8(value: str, size: int) -> str:
    raw = value.encode("utf-8")[:size]
    while raw:
        try:
            return raw.decode("utf-8")
        except UnicodeDecodeError:
            raw = raw[:-1]
    return ""


def _redactor():
    root_path = HERE if (HERE / "redaction.py").is_file() else HERE.parent / "overlays" / "redaction"
    root = str(root_path)
    if root not in sys.path:
        sys.path.insert(0, root)
    from redaction import redact
    return redact


def _redact_tree(value):
    redact = _redactor()
    if isinstance(value, list):
        items, changed = [], False
        for item in value:
            safe, item_changed = _redact_tree(item)
            items.append(safe)
            changed = changed or item_changed
        return items, changed
    if isinstance(value, dict):
        out, changed = {}, False
        for key, item in value.items():
            safe, item_changed = _redact_tree(item)
            out[key] = safe
            changed = changed or item_changed
        return out, changed
    if isinstance(value, str):
        safe = redact(value)
        return safe, safe != value
    return value, False


SELECTION_CARD_MAX_CHARS = 4800  # the boot card limit: 1,200 tokens at four characters per token


def _save_selection(row, redacted_card: str) -> None:
    """Remember the agent the owner loaded, for the Fleet boot layer (local file beside the account config; no IDs, no secrets)."""
    path = _config_path().parent / "selected-agent.json"
    if path.is_symlink():
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    value = {"schema": "guth.selected_agent.v1", "agent": row["displayName"], "identityRevision": row.get("identityRevisionId"),
             "selectedAt": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
             "card": redacted_card[:SELECTION_CARD_MAX_CHARS]}
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    os.replace(tmp, path)


def _compact_card(row, session, sink=None):
    identity_context, identity = _identity(row, session)
    source_card = identity.get("instructions")
    if not isinstance(source_card, str):
        raise RuntimeError("agent_card_unavailable")
    card = _redactor()(source_card)
    card_redacted = card != source_card
    if isinstance(sink, dict):
        sink["card"] = card
    lines, git_state = _git_log(row["agentId"])
    card_limit = 5200
    log_limit = 190
    card_text = _truncate_utf8(card, card_limit)
    logs = []
    used = 0
    for line in lines:
        line = _truncate_utf8(line, 150)
        encoded = (line + "\n").encode("utf-8")
        if used + len(encoded) > log_limit:
            break
        logs.append(line)
        used += len(encoded)
    result = {
        "agent": row["displayName"],
        "identityRevision": row.get("identityRevisionId"),
        "identityDigest": identity_context["context"]["identityDigest"],
        "card": card_text,
        "cardTruncated": len(card_text.encode("utf-8")) < len(card.encode("utf-8")),
        "cardSha256": hashlib.sha256(source_card.encode("utf-8")).hexdigest(),
        "cardRedacted": card_redacted,
        "gitLogWindowHours": 48,
        "gitLogState": git_state,
        "gitLog": logs,
    }
    encoded = json.dumps(result, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    while len(encoded) > MAX_CARD_RESULT_BYTES and (logs or card_text):
        if logs:
            logs.pop()
        else:
            card_text = _truncate_utf8(card_text, max(0, len(card_text.encode("utf-8")) - 32))
            result["cardTruncated"] = True
        result["card"] = card_text
        result["gitLog"] = logs
        encoded = json.dumps(result, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    if len(encoded) > MAX_CARD_RESULT_BYTES:
        raise RuntimeError("agent_card_exceeds_output_budget")
    result["cardTruncated"] = card_text != card
    result["cardMode"] = "redacted_context_only" if card_redacted else ("partial_context_only" if result["cardTruncated"] else "complete_card")
    encoded = json.dumps(result, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    if len(encoded) > MAX_CARD_RESULT_BYTES:
        raise RuntimeError("agent_card_exceeds_output_budget")
    return result


def _notebook_public(value, remove_scope=True):
    """Preserve document bytes and digests; omit only top-level transport identity fields."""
    if not isinstance(value, dict):
        return value
    return {k: v for k, v in value.items() if not (remove_scope and k in {"accountId", "humanUserId", "ownerId"})}


def _notebook_documents(row, session, limit=100):
    query = {"account_id": row["accountId"], "agent_id": row["agentId"]}
    if limit is not None:
        query["limit"] = str(limit)
    docs = account_get("/api/workspace/existing-fleet/notebook-documents", query, session=session)
    digest = docs.get("notebookContextDigest")
    if (docs.get("accountId") != row["accountId"] or docs.get("agentId") != row["agentId"]
            or not isinstance(digest, str) or not SHA256_RE.fullmatch(digest)):
        raise RuntimeError("notebook_document_context_unavailable")
    return query, digest, docs


TOOLS = [
    {"name": "guth_public_tool_search", "description": "Search the public Guth tool catalogue (anonymous; no account access).", "inputSchema": {"type": "object", "properties": {"query": {"type": "string", "minLength": 1, "maxLength": 256}, "limit": {"type": "integer", "minimum": 1, "maximum": 20}}, "required": ["query"], "additionalProperties": False}, "annotations": {"readOnlyHint": True}},
    {"name": "guth_public_tool_call", "description": "Call one allowlisted public Guth read tool (no private, write or paid tools; no cookie sent).", "inputSchema": {"type": "object", "properties": {"name": {"type": "string", "maxLength": 128}, "arguments": {"type": "object"}}, "required": ["name", "arguments"], "additionalProperties": False}, "annotations": {"readOnlyHint": True}},
    {"name": "guth_auth_status", "description": "Guth account session status (no identifiers returned).", "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False}, "annotations": {"readOnlyHint": True}},
    {"name": "guth_sign_in", "description": "Open the local Guth sign-in page (never pass credentials here).", "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False}, "annotations": {"readOnlyHint": False}},
    {"name": "guth_agent_directory", "description": "List agents in the signed-in account's directory.", "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False}, "annotations": {"readOnlyHint": True}},
    {"name": "guth_load_agent", "description": "Load an authorized agent's full card and recent Git log; selects it for the local boot.", "inputSchema": {"type": "object", "properties": {"agent": {"type": "string", "maxLength": 256}}, "required": ["agent"], "additionalProperties": False}, "annotations": {"readOnlyHint": True}},
    {"name": "guth_agent_notebook", "description": "List an agent's Notebook documents (max 100).", "inputSchema": {"type": "object", "properties": {"agent": {"type": "string", "maxLength": 256}, "limit": {"type": "integer", "minimum": 1, "maximum": 100}}, "required": ["agent"], "additionalProperties": False}, "annotations": {"readOnlyHint": True}},
    {"name": "guth_card", "description": "Your identity card (selected agent, or the named authorized agent).", "inputSchema": {"type": "object", "properties": {"agent": {"type": "string", "maxLength": 256}}, "additionalProperties": False}, "annotations": {"readOnlyHint": True}},
    {"name": "guth_recall", "description": "Search your notebook memory (keyword + vectors; from/to YYYY-MM-DD); open={file,line} reads that transcript. Reply has mode, degraded, abstain.", "inputSchema": {"type": "object", "properties": {"query": {"type": "string", "maxLength": 500}, "from": {"type": "string"}, "to": {"type": "string"}, "limit": {"type": "integer", "minimum": 1, "maximum": 20}, "open": {"type": "object", "properties": {"file": {"type": "string"}, "line": {"type": "integer"}}}}, "additionalProperties": False}, "annotations": {"readOnlyHint": True}},
    {"name": "guth_agent_notebook_read", "description": "Read a Notebook document by UUID in pages.", "inputSchema": {"type": "object", "properties": {"agent": {"type": "string", "maxLength": 256}, "document_id": {"type": "string", "pattern": "^[0-9a-fA-F-]{36}$"}, "offset": {"type": "integer", "minimum": 0, "maximum": 2097152}, "max_chars": {"type": "integer", "minimum": 1, "maximum": 12000}}, "required": ["agent", "document_id"], "additionalProperties": False}, "annotations": {"readOnlyHint": True}},
]


def _boot():
    """The Fleet pack's local boot layer (card, recall). Absent in packs that do not ship it."""
    root = HERE.parent / "boot"
    if not (root / "guth_boot.py").is_file():
        raise RuntimeError("local_memory_unavailable")
    sys.dont_write_bytecode = True
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))
    import guth_boot
    return guth_boot


def call(name, args):
    if not isinstance(args, dict):
        raise RuntimeError("invalid_arguments")
    if name == "guth_recall":
        try:
            return _boot().recall(args)
        except ValueError as exc:
            raise RuntimeError("recall_invalid_arguments: " + str(exc)[:120]) from None
    if name == "guth_card" and not args.get("agent"):
        return _boot().local_card()
    if name == "guth_card":
        name = "guth_load_agent"
    if name == "guth_public_tool_search":
        return _public_mcp().search(args.get("query"), args.get("limit", 8))
    if name == "guth_public_tool_call":
        return _public_mcp().call(args.get("name"), args.get("arguments", {}))
    if name == "guth_auth_status":
        try:
            cfg = _read_config()
            HumanAuth, settings_for_config = _auth_module()
            status = HumanAuth(settings_for_config(cfg)).status()
            return {"state": status.get("state", "UNAVAILABLE")}
        except Exception as exc:
            code = getattr(exc, "code", str(exc))
            detail = "CONFIG_MISSING" if code == "shared_account_config_missing" else "UNAVAILABLE"
            return {"state": "SIGNED_OUT", "detail": detail}
    if name == "guth_sign_in":
        config_path = _bootstrap_config_for_signin()
        HumanAuth, settings_for_config = _auth_module()
        cfg = json.loads(config_path.read_text(encoding="utf-8"))
        return HumanAuth(settings_for_config(cfg)).start_sign_in(config_path)
    if name == "guth_agent_directory":
        with account_session() as session:
            rows = _directory(session)
        return {"agents": [{k: r.get(k) for k in ("displayName", "address", "generation", "identityRevisionId", "permissions")} for r in rows], "completeness": "COMPLETE"}
    if name == "guth_load_agent":
        with account_session() as session:
            row = _select_agent(args.get("agent"), session)
            sink = {}
            result = _compact_card(row, session, sink)
        try:
            _save_selection(row, sink.get("card", ""))
        except (OSError, RuntimeError, ValueError):
            pass  # the card result stands; the boot layer then reports that no agent is selected
        return result
    if name == "guth_agent_notebook":
        with account_session() as session:
            row = _select_agent(args.get("agent"), session)
            limit = args.get("limit", 100)
            if not isinstance(limit, int) or isinstance(limit, bool) or not 1 <= limit <= 100:
                raise RuntimeError("notebook_limit_invalid")
            _, _, docs = _notebook_documents(row, session, limit)
            safe_documents, redacted = _redact_tree(docs.get("documents", []))
            return {"agent": row["displayName"], "documents": safe_documents, "limit": docs.get("limit"), "completeness": docs.get("completeness"), "nextCursor": docs.get("nextCursor"), "documentContentReturnedUnmodified": not redacted, "clientRedactionApplied": redacted, "serverSourceDigestsReferToOriginalResponse": True}
    if name == "guth_agent_notebook_read":
        document_id = args.get("document_id")
        if not isinstance(document_id, str) or not UUID_RE.fullmatch(document_id):
            raise RuntimeError("notebook_document_id_invalid")
        offset = args.get("offset", 0)
        max_chars = args.get("max_chars", NOTEBOOK_PAGE_DEFAULT_CHARS)
        if not isinstance(offset, int) or isinstance(offset, bool) or not 0 <= offset <= NOTEBOOK_MAX_OFFSET:
            raise RuntimeError("notebook_page_offset_invalid")
        if not isinstance(max_chars, int) or isinstance(max_chars, bool) or not 1 <= max_chars <= NOTEBOOK_PAGE_MAX_CHARS:
            raise RuntimeError("notebook_page_size_invalid")
        with account_session() as session:
            row = _select_agent(args.get("agent"), session)
            query, digest, _ = _notebook_documents(row, session, None)
            doc = account_get("/api/workspace/existing-fleet/notebook-documents/" + document_id, query, notebook_context=digest, session=session)
            if doc.get("accountId") != row["accountId"] or doc.get("agentId") != row["agentId"] or doc.get("notebookContextDigest") != digest:
                raise RuntimeError("notebook_context_mismatch")
            safe_doc, redacted = _redact_tree(doc)
            notebook = safe_doc.get("notebook") if isinstance(safe_doc, dict) else None
            if not isinstance(notebook, dict) or not isinstance(notebook.get("snapshot_text"), str):
                raise RuntimeError("notebook_snapshot_unavailable")
            snapshot = notebook["snapshot_text"]
            if len(snapshot) > NOTEBOOK_MAX_OFFSET:
                raise RuntimeError("notebook_snapshot_too_large")
            total = len(snapshot)
            page = snapshot[offset:offset + max_chars]
            next_offset = offset + len(page) if offset + len(page) < total else None
            source_notebook = doc.get("notebook", {})
            metadata = {"recordId": source_notebook.get("record_id"), "revisionId": source_notebook.get("revision_id"),
                        "revisionNumber": source_notebook.get("revision_number"), "contentDigest": source_notebook.get("content_digest")}
            return {"agent": row["displayName"], "document": metadata, "snapshotPage": page,
                    "pagination": {"offset": offset, "units": "unicode_codepoints", "returnedChars": len(page),
                                   "totalChars": total, "maxChars": max_chars, "nextOffset": next_offset,
                                   "truncated": next_offset is not None},
                    "documentContentReturnedUnmodified": not redacted, "clientRedactionApplied": redacted,
                    "serverSourceDigestsReferToOriginalResponse": True,
                    "sourceDigestScope": "notebook.snapshot_text in original server response"}
    raise RuntimeError("tool_not_found")


def response(req):
    method = req.get("method")
    request_id = req.get("id")
    if method == "initialize":
        return {"jsonrpc": "2.0", "id": request_id, "result": {"protocolVersion": req.get("params", {}).get("protocolVersion", "2025-03-26"), "capabilities": {"tools": {}}, "serverInfo": {"name": "guth-account-shared", "version": "0.6.3"}}}
    if method == "notifications/initialized":
        return None
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": request_id, "result": {"tools": TOOLS}}
    if method == "tools/call":
        params = req.get("params", {})
        name = params.get("name")
        try:
            result = call(name, params.get("arguments", {}))
            return {"jsonrpc": "2.0", "id": request_id, "result": {"content": [{"type": "text", "text": json.dumps(result, ensure_ascii=False, separators=(",", ":"))}]}}
        except Exception as exc:
            code = getattr(exc, "code", str(exc))
            return {"jsonrpc": "2.0", "id": request_id, "result": {"content": [{"type": "text", "text": "Guth account tool: " + str(code)}], "isError": True}}
    return {"jsonrpc": "2.0", "id": request_id, "error": {"code": -32601, "message": "method not found"}}


def _safe_request_id(value):
    if isinstance(value, bool) or not isinstance(value, (str, int)):
        return None
    if isinstance(value, str) and len(value) > 256:
        return None
    return value


def _emit_json(value, request_id=None):
    try:
        payload = json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode("utf-8") + b"\n"
    except (UnicodeError, TypeError, ValueError, RecursionError):
        fallback = {"jsonrpc": "2.0", "id": _safe_request_id(request_id),
                    "error": {"code": -32603, "message": "response encoding failed"}}
        payload = json.dumps(fallback, ensure_ascii=True, separators=(",", ":")).encode("ascii") + b"\n"
    output = getattr(sys.stdout, "buffer", None)
    if output is not None:
        output.write(payload)
        output.flush()
        return
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="strict")
    sys.stdout.write(payload.decode("utf-8"))
    sys.stdout.flush()


def main():
    input_stream = getattr(sys.stdin, "buffer", None)
    if input_stream is None:
        if hasattr(sys.stdin, "reconfigure"):
            sys.stdin.reconfigure(encoding="utf-8", errors="strict")
        input_lines = (line.encode("utf-8") for line in sys.stdin)
    else:
        input_lines = input_stream
    for raw_line in input_lines:
        request_id = None
        try:
            line = raw_line.decode("utf-8")
            req = json.loads(line)
            if not isinstance(req, dict):
                _emit_json({"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "Parse error"}})
                continue
            request_id = _safe_request_id(req.get("id"))
            result = response(req)
            if result is not None:
                _emit_json(result, request_id)
        except (UnicodeError, json.JSONDecodeError, TypeError, ValueError):
            _emit_json({"jsonrpc": "2.0", "id": request_id, "error": {"code": -32700, "message": "Parse error"}}, request_id)
        except Exception:
            _emit_json({"jsonrpc": "2.0", "id": request_id, "error": {"code": -32603, "message": "Internal error"}}, request_id)


if __name__ == "__main__":
    main()
