"""Bounded public Guth discovery/read bridge; never borrows an owner session.

Discovery is not execution authority. Private Notebook, agent creation, payment,
publication and generic execution remain outside this bridge's allowlist.
"""
from __future__ import annotations

import ipaddress
import json
import re
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

PUBLIC_ENDPOINT = "https://guthlabs.ai/mcp"
PROTOCOL = "2025-06-18"
SUPPORTED = {"2024-11-05", "2025-03-26", PROTOCOL, "2025-11-25"}
MAX_RESPONSE = 2_000_000
MAX_ARGUMENTS = 64_000
READ_TOOLS = frozenset({
    "guth_search", "get_instrument", "instrument_policy", "list_services",
    "list_fieldguides", "read_fieldguide", "search_fieldguides",
    "list_guides", "read_guide", "search_guides", "news_today",
    "calculate_sha256", "verify_checksum", "parse_url", "check_contrast",
})
TOOL_NAME = re.compile(r"^[A-Za-z0-9_][A-Za-z0-9_.-]{0,127}$")


class PublicMCPError(RuntimeError):
    pass


def _bounded_json(value, limit: int, error: str) -> bytes:
    pending = [(value, 0)]
    nodes = 0
    while pending:
        item, depth = pending.pop()
        nodes += 1
        if depth > 24 or nodes > 20_000:
            raise PublicMCPError(error)
        if isinstance(item, dict):
            if any(not isinstance(key, str) for key in item):
                raise PublicMCPError(error)
            pending.extend((child, depth + 1) for child in item.values())
        elif isinstance(item, list):
            pending.extend((child, depth + 1) for child in item)
    try:
        encoded = json.dumps(value, ensure_ascii=False, allow_nan=False).encode("utf-8")
    except (TypeError, ValueError, RecursionError):
        raise PublicMCPError(error) from None
    if len(encoded) > limit:
        raise PublicMCPError(error)
    return encoded


def _strict_json(text):
    def invalid_constant(_):
        raise ValueError("non-standard JSON constant")
    return json.loads(text, parse_constant=invalid_constant)


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def _endpoint(value: str, allow_loopback: bool) -> str:
    parsed = urlsplit(value)
    if parsed.username or parsed.password or parsed.query or parsed.fragment:
        raise PublicMCPError("public_endpoint_invalid")
    if value == PUBLIC_ENDPOINT:
        return value
    try:
        loopback = parsed.hostname == "localhost" or ipaddress.ip_address(parsed.hostname or "").is_loopback
    except ValueError:
        loopback = False
    if (allow_loopback and parsed.scheme == "http" and loopback
            and parsed.port and parsed.path == "/mcp"):
        return value
    raise PublicMCPError("public_endpoint_invalid")


class PublicMCP:
    def __init__(self, endpoint: str = PUBLIC_ENDPOINT, *, allow_loopback: bool = False):
        # Loopback is an explicit constructor seam for isolated tests, not a tool argument.
        self.endpoint = _endpoint(endpoint, allow_loopback)
        self.opener = build_opener(_NoRedirect)
        self.session = None
        self.protocol = PROTOCOL
        self.sequence = 0
        self.initialized = False
        self.catalogue = None

    def _rpc(self, method: str, params: dict, *, notification: bool = False):
        self.sequence += 1
        request_id = self.sequence
        payload = {"jsonrpc": "2.0", "method": method, "params": params}
        if not notification:
            payload["id"] = request_id
        headers = {
            "Content-Type": "application/json", "Accept": "application/json, text/event-stream",
            "User-Agent": "Guth-Plugin/0.6", "MCP-Protocol-Version": self.protocol,
        }
        if self.session:
            headers["Mcp-Session-Id"] = self.session
        request = Request(self.endpoint, data=json.dumps(payload).encode("utf-8"), headers=headers, method="POST")
        try:
            with self.opener.open(request, timeout=15) as response:
                if response.geturl() != self.endpoint or response.status not in {200, 202}:
                    raise PublicMCPError("public_mcp_transport_failed")
                raw = response.read(MAX_RESPONSE + 1)
                content_type = response.headers.get_content_type()
                session = response.headers.get("Mcp-Session-Id")
        except HTTPError as exc:
            raise PublicMCPError("public_mcp_http_" + str(exc.code)) from None
        except (URLError, TimeoutError, OSError):
            raise PublicMCPError("public_mcp_unavailable") from None
        if len(raw) > MAX_RESPONSE:
            raise PublicMCPError("public_mcp_response_too_large")
        if session:
            if (len(session) > 4096 or any(ord(c) < 33 or ord(c) > 126 for c in session)
                    or self.session is not None and session != self.session):
                raise PublicMCPError("public_mcp_session_invalid")
            self.session = session
        if notification:
            # This notification has no JSON-RPC result; its transport must still succeed.
            return None
        try:
            text = raw.decode("utf-8")
            if content_type == "application/json":
                candidates = [_strict_json(text)]
            elif content_type == "text/event-stream":
                candidates = []
                # SSE uses CR/LF terminators. Unicode paragraph/line separators
                # inside valid JSON strings are payload, not stream framing.
                events = text.replace("\r\n", "\n").replace("\r", "\n")
                for event in events.split("\n\n"):
                    data = "\n".join(line[5:].lstrip(" ") for line in event.split("\n") if line.startswith("data:"))
                    if data:
                        candidates.append(_strict_json(data))
            else:
                raise PublicMCPError("public_mcp_content_type_invalid")
        except (UnicodeError, ValueError, RecursionError):
            raise PublicMCPError("public_mcp_response_invalid") from None
        matches = [value for value in candidates if isinstance(value, dict)
            and type(value.get("id")) is int and value["id"] == request_id]
        if len(matches) != 1 or matches[0].get("jsonrpc") != "2.0":
            raise PublicMCPError("public_mcp_response_invalid")
        answer = matches[0]
        if "error" in answer:
            # Do not relay arbitrary upstream error text or stack traces.
            raise PublicMCPError("public_mcp_rpc_failed")
        if not isinstance(answer.get("result"), dict):
            raise PublicMCPError("public_mcp_response_invalid")
        return answer["result"]

    def _initialize(self):
        if self.initialized:
            return
        result = self._rpc("initialize", {"protocolVersion": PROTOCOL, "capabilities": {},
            "clientInfo": {"name": "guth-v06-public-reader", "version": "0.6.3"}})
        if result.get("protocolVersion") not in SUPPORTED:
            raise PublicMCPError("public_mcp_protocol_unsupported")
        self.protocol = result["protocolVersion"]
        self._rpc("notifications/initialized", {}, notification=True)
        self.initialized = True

    def tools(self) -> list[dict]:
        if self.catalogue is not None:
            return self.catalogue
        self._initialize()
        cursor = None
        seen_cursors = set()
        catalogue = []
        names = set()
        for _ in range(4):
            result = self._rpc("tools/list", {"cursor": cursor} if cursor else {})
            tools = result.get("tools")
            if not isinstance(tools, list) or len(tools) > 512:
                raise PublicMCPError("public_catalogue_invalid")
            for tool in tools:
                if (not isinstance(tool, dict) or not isinstance(tool.get("name"), str)
                        or not TOOL_NAME.fullmatch(tool["name"]) or tool["name"] in names
                        or not isinstance(tool.get("inputSchema"), dict)):
                    raise PublicMCPError("public_catalogue_invalid")
                _bounded_json(tool, 64_000, "public_catalogue_schema_invalid")
                if tool["inputSchema"].get("type") != "object":
                    raise PublicMCPError("public_catalogue_schema_invalid")
                names.add(tool["name"])
                catalogue.append(tool)
            if len(catalogue) > 512:
                raise PublicMCPError("public_catalogue_too_large")
            cursor = result.get("nextCursor")
            if cursor is None:
                self.catalogue = catalogue
                return catalogue
            if not isinstance(cursor, str) or not cursor or len(cursor) > 512 or cursor in seen_cursors:
                raise PublicMCPError("public_catalogue_cursor_invalid")
            seen_cursors.add(cursor)
        raise PublicMCPError("public_catalogue_incomplete")

    def search(self, query: str, limit: int = 8) -> dict:
        if not isinstance(query, str) or not query.strip() or len(query) > 256:
            raise PublicMCPError("public_search_query_invalid")
        if not isinstance(limit, int) or isinstance(limit, bool) or not 1 <= limit <= 20:
            raise PublicMCPError("public_search_limit_invalid")
        words = query.casefold().split()
        scored = []
        for tool in self.tools():
            description = tool.get("description", "")
            description = description if isinstance(description, str) else ""
            haystack = (tool["name"] + " " + description).casefold()
            score = sum(word in haystack for word in words)
            if score:
                scored.append((score, tool["name"], tool))
        scored.sort(key=lambda row: (-row[0], row[1]))
        return {"visibility": "anonymous_public", "ownerSessionUsed": False,
            "tools": [{**tool, "executionState": "public_read_allowed" if name in READ_TOOLS
                else "not_admitted_by_this_bridge"} for _, name, tool in scored[:limit]],
            "matchingTools": len(scored), "returnedTools": min(limit, len(scored))}

    def call(self, name: str, arguments: dict) -> dict:
        if not isinstance(name, str) or name not in READ_TOOLS:
            raise PublicMCPError("public_tool_execution_not_admitted")
        if not isinstance(arguments, dict):
            raise PublicMCPError("public_tool_arguments_invalid")
        _bounded_json(arguments, MAX_ARGUMENTS, "public_tool_arguments_invalid_or_too_large")
        if not any(tool["name"] == name for tool in self.tools()):
            raise PublicMCPError("public_tool_not_discovered")
        result = self._rpc("tools/call", {"name": name, "arguments": arguments})
        return {"visibility": "anonymous_public", "ownerSessionUsed": False, "result": result}
