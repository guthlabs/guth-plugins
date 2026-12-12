"""Short-lived loopback host for the shared Guth / Plugin auth wall."""
from __future__ import annotations

import argparse
import json
import secrets
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

from auth_wall_page import render_plugin_auth_wall
from human_auth import HumanAuth, HumanAuthError, settings_for_config

ASSET_ROOT = Path(__file__).parents[1] / "assets" / "auth-wall"
MAX_BODY = 4096
SUCCESS_GRACE_SECONDS = 15


class LoginServer(ThreadingHTTPServer):
    daemon_threads = True
    def __init__(self, address, auth: HumanAuth, idle_seconds: int):
        super().__init__(address, LoginHandler)
        self.auth, self.idle_seconds = auth, idle_seconds
        self.csrf, self.started_at, self.last_activity, self.completed, self.completed_at = secrets.token_urlsafe(32), time.monotonic(), time.monotonic(), False, None
        self._connections = threading.BoundedSemaphore(4)
    def get_request(self):
        request, address = super().get_request(); request.settimeout(5); return request, address
    def process_request(self, request, client_address):
        if not self._connections.acquire(blocking=False): request.close(); return
        return super().process_request(request, client_address)
    def process_request_thread(self, request, client_address):
        try: return super().process_request_thread(request, client_address)
        finally: self._connections.release()
    def touch(self): self.last_activity = time.monotonic()


class LoginHandler(BaseHTTPRequestHandler):
    server: LoginServer
    def log_message(self, format: str, *args: Any) -> None: pass
    def _origin_ok(self) -> bool:
        origin = f"http://127.0.0.1:{self.server.server_port}"
        return self._host_ok() and self.headers.get("Origin") == origin
    def _host_ok(self) -> bool:
        return self.headers.get("Host") == f"127.0.0.1:{self.server.server_port}"
    def _csrf_ok(self) -> bool:
        return f"guth_login_csrf={self.server.csrf}" in self.headers.get("Cookie", "").split("; ")
    def _send(self, status: int, content_type: str, raw: bytes, cookie: bool = False) -> None:
        self.send_response(status); self.send_header("Content-Type", content_type); self.send_header("Cache-Control", "no-store"); self.send_header("Referrer-Policy", "no-referrer"); self.send_header("X-Frame-Options", "DENY")
        self.send_header("Content-Security-Policy", "default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; base-uri 'none'; form-action 'none'; object-src 'none'; frame-ancestors 'none'")
        if cookie: self.send_header("Set-Cookie", f"guth_login_csrf={self.server.csrf}; HttpOnly; SameSite=Strict; Path=/")
        self.send_header("Content-Length", str(len(raw))); self.end_headers(); self.wfile.write(raw)
    def _json(self, status: int, value: dict[str, Any]) -> None:
        self._send(status, "application/json; charset=utf-8", json.dumps(value, separators=(",", ":")).encode("utf-8"))
    def do_GET(self) -> None:
        if not self._host_ok(): self._json(400, {"error": "AUTH_REQUEST_INVALID"}); return
        # Session inspection can refresh the remote account cookie, so the
        # local route is a CSRF-bound POST. A GET is inert even for this host.
        if self.path == "/api/auth/session": self._json(405, {"error": "AUTH_METHOD_NOT_ALLOWED"}); return
        self.server.touch()
        if self.path == "/": self._send(200, "text/html; charset=utf-8", render_plugin_auth_wall().encode("utf-8"), cookie=True); return
        if self.path == "/complete":
            self._send(200, "text/html; charset=utf-8", b"<!doctype html><title>Guth Plugin</title><p>Return to the Guth Plugin sign-in page to continue.</p>"); return
        assets = {"/shared/guth-auth-wall.css": ("guth-auth-wall.css", "text/css; charset=utf-8"), "/shared/guth-auth-wall.js": ("guth-auth-wall.js", "text/javascript; charset=utf-8")}
        if self.path in assets:
            name, content_type = assets[self.path]
            try: raw = (ASSET_ROOT / name).read_bytes()
            except OSError: self.send_error(404); return
            self._send(200, content_type, raw); return
        if self.path == "/api/auth/capabilities": self._json(200, {"capabilities": {"signup": False, "phone": False, "recovery": False}}); return
        self.send_error(404)
    def do_POST(self) -> None:
        self.server.touch()
        if not self._origin_ok() or not self._csrf_ok(): self._json(403, {"error": "AUTH_REQUEST_INVALID"}); return
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= MAX_BODY: raise ValueError
            payload = json.loads(self.rfile.read(size).decode("utf-8"))
            if not isinstance(payload, dict): raise ValueError
        except (ValueError, UnicodeDecodeError, json.JSONDecodeError): self._json(400, {"error": "AUTH_REQUEST_INVALID"}); return
        if self.path == "/api/auth/session":
            state = self.server.auth.status(); self._json(200, {"authenticated": state.get("state") == "SIGNED_IN"}); return
        if self.path == "/api/auth/sign-in":
            try: result = self.server.auth.sign_in_password(payload)
            except HumanAuthError as exc:
                statuses = {
                    "auth_credentials_rejected": 401,
                    "auth_email_unconfirmed": 401,
                    "auth_rate_limited": 429,
                    "auth_mfa_required": 409,
                    "auth_identifier_invalid": 400,
                    "auth_credentials_invalid": 400,
                }
                self._json(statuses.get(exc.code, 503), {"error": exc.code}); return
            authenticated = result["state"] == "SIGNED_IN"; self._json(200, {"authenticated": authenticated})
            # Do not let main close daemon request threads until this complete
            # response has been written to the browser connection.
            if authenticated: self.server.completed, self.server.completed_at = True, time.monotonic()
            return
        if self.path == "/api/auth/sign-up":
            self._json(405, {"error": "auth_method_not_allowed"}); return
        if self.path == "/api/auth/sign-out":
            try: self.server.auth.sign_out()
            except HumanAuthError: self._json(503, {"error": "auth_session_unavailable"}); return
            self._json(200, {"authenticated": False}); return
        if self.path == "/api/auth/recovery/start": self._json(405, {"error": "auth_method_not_allowed"}); return
        self.send_error(404)


def _remove_broker(path: Path | None, nonce: str | None) -> None:
    if path is None or nonce is None: return
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(value, dict) and value.get("nonce") == nonce: path.unlink(missing_ok=True)
    except (OSError, ValueError, json.JSONDecodeError): pass


def main() -> int:
    parser = argparse.ArgumentParser(); parser.add_argument("--config", type=Path, required=True); parser.add_argument("--broker-file", type=Path); parser.add_argument("--broker-nonce"); args = parser.parse_args()
    try:
        config = json.loads(args.config.read_text(encoding="utf-8")); auth = HumanAuth(settings_for_config(config)); server = LoginServer(("127.0.0.1", 0), auth, auth.settings.idle_seconds)
    except (OSError, TypeError, ValueError, HumanAuthError): return 2
    try:
        print(json.dumps({"login_url": f"http://127.0.0.1:{server.server_port}/"}), flush=True)
        server.timeout = .5
        idle_cutoff = min(120, server.idle_seconds)
        absolute_deadline = server.started_at + server.idle_seconds
        while time.monotonic() < absolute_deadline:
            now = time.monotonic()
            if server.completed:
                if now >= min(absolute_deadline, (server.completed_at or now) + SUCCESS_GRACE_SECONDS): break
            elif now - server.last_activity >= idle_cutoff:
                break
            server.handle_request()
        return 0
    finally:
        server.server_close(); _remove_broker(args.broker_file, args.broker_nonce)


if __name__ == "__main__": raise SystemExit(main())
