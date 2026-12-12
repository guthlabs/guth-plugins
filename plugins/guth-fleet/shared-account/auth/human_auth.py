"""Human-owned Guth account session for the local Plugin.

The Plugin submits credentials only to Guth's canonical account service over
HTTPS. It stores the site's opaque HttpOnly session cookie under Windows
DPAPI and confirms it again through the site's authenticated session route.
No account identifier is fixed in the client; the session endpoint is the
authority for which Guth account is signed in.
"""
from __future__ import annotations

import json
import os
import re
import secrets
import subprocess
import sys
import threading
import time
from datetime import datetime, timezone
from contextlib import contextmanager
from dataclasses import dataclass
from email.utils import parsedate_to_datetime
from http.cookies import SimpleCookie
from pathlib import Path
from queue import Empty, Queue
from typing import Any, Mapping
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener


ACCOUNT_ORIGIN = "https://guthlabs.ai"
ACCOUNT_COOKIE = "__Host-guth_session"
UUID_RE = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[1-8][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$", re.I)
EMAIL_RE = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")
CSRF_TOKEN_RE = re.compile(r"^[0-9a-f]{64}$", re.I)
MAX_RESPONSE_BYTES = 128 * 1024
MAX_COOKIE_CHARS = 2048
BROKER_START_SECONDS = 5
_LOCK = threading.Lock()


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


_AUTH_OPENER = build_opener(_NoRedirect)


class HumanAuthError(RuntimeError):
    """A non-sensitive failure suitable for a local Plugin response."""

    def __init__(self, code: str) -> None:
        self.code = code
        super().__init__(code)


@dataclass(frozen=True)
class HumanAuthSettings:
    state_root: Path
    powershell: Path
    idle_seconds: int


def settings_for_config(config: Mapping[str, Any]) -> HumanAuthSettings:
    """Read only the local protected-state location and broker settings."""
    auth = config.get("human_auth")
    if not isinstance(auth, Mapping):
        raise HumanAuthError("auth_not_configured")
    state_root = config.get("state_root")
    if not isinstance(state_root, str) or not Path(state_root).is_absolute():
        raise HumanAuthError("auth_not_configured")
    powershell = auth.get("powershell")
    if not isinstance(powershell, str) or not Path(powershell).is_absolute():
        raise HumanAuthError("auth_not_configured")
    idle_seconds = auth.get("idle_seconds", 300)
    if not isinstance(idle_seconds, int) or isinstance(idle_seconds, bool) or not 60 <= idle_seconds <= 600:
        raise HumanAuthError("auth_not_configured")
    return HumanAuthSettings(Path(state_root), Path(powershell), idle_seconds)


def validate_signin_payload(payload: Mapping[str, Any]) -> dict[str, str]:
    email = payload.get("email", payload.get("identifier"))
    password = payload.get("password")
    if not isinstance(email, str) or not EMAIL_RE.fullmatch(email.strip()):
        raise HumanAuthError("auth_identifier_invalid")
    if not isinstance(password, str) or not password or len(password.encode("utf-8")) > 512:
        raise HumanAuthError("auth_credentials_invalid")
    return {"email": email.strip(), "password": password}


class DPAPISessionStore:
    """Store one current Guth account's opaque site cookie, encrypted per user."""

    _PROTECT = (
        "Add-Type -AssemblyName System.Security;"
        "$raw=[Console]::In.ReadToEnd();"
        "$bytes=[Text.Encoding]::UTF8.GetBytes($raw);"
        "$blob=[Security.Cryptography.ProtectedData]::Protect($bytes,$null,[Security.Cryptography.DataProtectionScope]::CurrentUser);"
        "[Console]::Out.Write([Convert]::ToBase64String($blob))"
    )
    _UNPROTECT = (
        "Add-Type -AssemblyName System.Security;"
        "$raw=[Console]::In.ReadToEnd();"
        "$blob=[Convert]::FromBase64String($raw);"
        "$bytes=[Security.Cryptography.ProtectedData]::Unprotect($blob,$null,[Security.Cryptography.DataProtectionScope]::CurrentUser);"
        "[Console]::Out.Write([Text.Encoding]::UTF8.GetString($bytes))"
    )

    def __init__(self, settings: HumanAuthSettings) -> None:
        self.settings = settings

    @property
    def path(self) -> Path:
        return self.settings.state_root / "guth-account-session.dpapi"

    @property
    def lock_path(self) -> Path:
        return self.settings.state_root / "guth-account-session.lock"

    @contextmanager
    def serialized(self):
        self._reject_reparse_path()
        self.settings.state_root.mkdir(parents=True, exist_ok=True)
        deadline = time.monotonic() + 30
        descriptor: int | None = None
        while descriptor is None:
            try:
                descriptor = os.open(self.lock_path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            except FileExistsError:
                try:
                    info = self.lock_path.lstat()
                    if self.lock_path.is_symlink() or getattr(info, "st_file_attributes", 0) & 0x400:
                        raise HumanAuthError("auth_session_invalid")
                    if time.time() - info.st_mtime > 60:
                        self.lock_path.unlink()
                        continue
                except OSError:
                    raise HumanAuthError("auth_session_invalid") from None
                if time.monotonic() >= deadline:
                    raise HumanAuthError("auth_session_busy")
                time.sleep(0.05)
        try:
            yield
        finally:
            try:
                os.close(descriptor)
            finally:
                try:
                    self.lock_path.unlink(missing_ok=True)
                except OSError:
                    pass

    def load(self) -> dict[str, str] | None:
        self._reject_reparse_path()
        if not self.path.exists():
            return None
        if not self.path.is_file() or self.path.is_symlink():
            raise HumanAuthError("auth_session_invalid")
        try:
            raw = self.path.read_text(encoding="ascii")
            value = json.loads(self._run(self._UNPROTECT, raw))
        except (OSError, UnicodeError, ValueError, json.JSONDecodeError):
            raise HumanAuthError("auth_session_invalid") from None
        if (not isinstance(value, dict) or set(value) != {"cookie", "user_id"}
                or not isinstance(value.get("cookie"), str) or not self._valid_cookie_value(value["cookie"])
                or not isinstance(value.get("user_id"), str) or UUID_RE.fullmatch(value["user_id"]) is None):
            raise HumanAuthError("auth_session_invalid")
        return value

    def save(self, session: Mapping[str, Any]) -> None:
        safe = {"cookie": session["cookie"], "user_id": session["user_id"]}
        if (not self._valid_cookie_value(safe["cookie"]) or not isinstance(safe["user_id"], str)
                or UUID_RE.fullmatch(safe["user_id"]) is None):
            raise HumanAuthError("auth_session_invalid")
        self._reject_reparse_path()
        self.settings.state_root.mkdir(parents=True, exist_ok=True)
        if self.settings.state_root.is_symlink() or not self.settings.state_root.is_dir():
            raise HumanAuthError("auth_session_invalid")
        encrypted = self._run(self._PROTECT, json.dumps(safe, separators=(",", ":")))
        temporary = self.path.with_name(self.path.name + "." + secrets.token_hex(12) + ".tmp")
        try:
            with temporary.open("x", encoding="ascii", newline="") as out:
                out.write(encrypted)
            os.replace(temporary, self.path)
        except (OSError, ValueError):
            try:
                temporary.unlink(missing_ok=True)
            except OSError:
                pass
            raise HumanAuthError("auth_session_store_failed") from None

    def clear(self) -> None:
        self._reject_reparse_path()
        try:
            if self.path.exists():
                if self.path.is_symlink() or not self.path.is_file():
                    raise HumanAuthError("auth_session_invalid")
                self.path.unlink()
        except OSError:
            raise HumanAuthError("auth_session_clear_failed") from None

    @staticmethod
    def _valid_cookie_value(value: Any) -> bool:
        return isinstance(value, str) and 0 < len(value) <= MAX_COOKIE_CHARS and not any(ch.isspace() or ch in ";,\r\n" for ch in value)

    def _run(self, command: str, value: str) -> str:
        if not self.settings.powershell.is_file() or self.settings.powershell.is_symlink():
            raise HumanAuthError("auth_not_configured")
        flags = getattr(subprocess, "CREATE_NO_WINDOW", 0) if os.name == "nt" else 0
        try:
            result = subprocess.run(
                [str(self.settings.powershell), "-NoLogo", "-NoProfile", "-NonInteractive", "-Command", command],
                input=value, capture_output=True, text=True, encoding="utf-8", errors="strict", timeout=10,
                check=False, creationflags=flags,
            )
        except (OSError, subprocess.TimeoutExpired):
            raise HumanAuthError("auth_session_protection_unavailable") from None
        if result.returncode != 0 or len(result.stdout.encode("utf-8")) > MAX_RESPONSE_BYTES:
            raise HumanAuthError("auth_session_protection_unavailable")
        return result.stdout

    def _reject_reparse_path(self) -> None:
        current = self.settings.state_root
        for candidate in (current, *current.parents):
            if not candidate.exists() and not candidate.is_symlink():
                continue
            try:
                info = candidate.lstat()
            except OSError:
                raise HumanAuthError("auth_session_invalid") from None
            if candidate.is_symlink() or getattr(info, "st_file_attributes", 0) & 0x400:
                raise HumanAuthError("auth_session_invalid")


class HumanAuth:
    def __init__(self, settings: HumanAuthSettings, opener=None) -> None:
        self.settings = settings
        self.store = DPAPISessionStore(settings)
        self._opener = opener or _AUTH_OPENER

    def status(self) -> dict[str, Any]:
        try:
            with _LOCK, self.store.serialized():
                session = self.store.load()
                if session is None:
                    return {"state": "SIGNED_OUT"}
                response = self._request("GET", "/api/auth/session", cookie=session["cookie"])
                if response.status in {401, 403} or (response.status == 200 and response.value.get("authenticated") is False):
                    self.store.clear()
                    return {"state": "SIGNED_OUT"}
                account = self._verified_account(response, expected_user_id=session["user_id"])
                if response.cookie_deleted:
                    raise HumanAuthError("auth_protocol_invalid")
                cookie = response.cookie or session["cookie"]
                if cookie != session["cookie"]:
                    self.store.save({"cookie": cookie, "user_id": account["id"]})
                return {"state": "SIGNED_IN", "human_owner_id": account["id"], "expires_at": response.value.get("expiresAt")}
        except HumanAuthError as exc:
            return {"state": "UNAVAILABLE", "detail": exc.code}

    def sign_in_password(self, payload: Mapping[str, Any]) -> dict[str, Any]:
        credentials = validate_signin_payload(payload)
        response = self._request("POST", "/api/auth/sign-in", {
            "email": credentials["email"], "password": credentials["password"], "returnTo": "/home",
        }, origin=True)
        self._raise_signin_failure(response)
        if response.value.get("mfaRequired") is True:
            raise HumanAuthError("auth_mfa_required")
        account = self._verified_account(response)
        if not response.cookie:
            raise HumanAuthError("auth_session_not_created")
        confirmed = self._request("GET", "/api/auth/session", cookie=response.cookie)
        verified = self._verified_account(confirmed, expected_user_id=account["id"])
        if confirmed.cookie_deleted:
            raise HumanAuthError("auth_protocol_invalid")
        cookie = confirmed.cookie or response.cookie
        with _LOCK, self.store.serialized():
            self.store.save({"cookie": cookie, "user_id": verified["id"]})
        return {"state": "SIGNED_IN", "human_owner_id": verified["id"], "expires_at": confirmed.value.get("expiresAt")}

    def sign_out(self) -> dict[str, Any]:
        with _LOCK, self.store.serialized():
            session = self.store.load()
            if session is None:
                return {"state": "SIGNED_OUT", "remote_revocation": "NOT_NEEDED"}
            remote = "UNCONFIRMED"
            try:
                current = self._request("GET", "/api/auth/session", cookie=session["cookie"])
                if current.status == 200 and current.value.get("authenticated") is True:
                    csrf = current.value.get("csrfToken")
                    if isinstance(csrf, str) and csrf:
                        signed_out = self._request("POST", "/api/auth/sign-out", cookie=current.cookie or session["cookie"], csrf=csrf, origin=True)
                        remote = "CONFIRMED" if signed_out.status == 200 else "UNCONFIRMED"
                elif current.status in {401, 403} or current.value.get("authenticated") is False:
                    remote = "CONFIRMED"
            except HumanAuthError:
                pass
            self.store.clear()
            return {"state": "SIGNED_OUT", "remote_revocation": remote}

    def _request(self, method: str, path: str, payload: Mapping[str, Any] | None = None, *, cookie: str | None = None, csrf: str | None = None, origin: bool = False) -> "_AccountResponse":
        if path not in {"/api/auth/sign-in", "/api/auth/session", "/api/auth/sign-out"}:
            raise HumanAuthError("auth_protocol_invalid")
        headers = {"Accept": "application/json", "User-Agent": "Guth-Plugin/0.6"}
        if origin:
            headers["Origin"] = ACCOUNT_ORIGIN
        if cookie:
            headers["Cookie"] = f"{ACCOUNT_COOKIE}={cookie}"
        if csrf:
            headers["X-Guth-CSRF"] = csrf
        body = None
        if payload is not None:
            body = json.dumps(payload, separators=(",", ":")).encode("utf-8")
            headers["Content-Type"] = "application/json"
        request = Request(ACCOUNT_ORIGIN + path, data=body, method=method, headers=headers)
        try:
            try:
                response = self._opener.open(request, timeout=15)
            except HTTPError as exc:
                response = exc
            with response:
                raw = response.read(MAX_RESPONSE_BYTES + 1)
                status = int(response.status)
                response_headers = response.headers
        except (URLError, OSError, TimeoutError):
            raise HumanAuthError("auth_service_unavailable") from None
        if len(raw) > MAX_RESPONSE_BYTES:
            raise HumanAuthError("auth_protocol_invalid")
        try:
            value = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            raise HumanAuthError("auth_protocol_invalid") from None
        if not isinstance(value, dict):
            raise HumanAuthError("auth_protocol_invalid")
        cookie, cookie_deleted = self._session_cookie(response_headers)
        return _AccountResponse(status, value, cookie, cookie_deleted)

    @staticmethod
    def _session_cookie(headers) -> tuple[str | None, bool]:
        values = headers.get_all("Set-Cookie", []) if headers is not None else []
        selected = []
        for raw in values:
            parsed = SimpleCookie()
            try:
                parsed.load(raw)
            except (TypeError, ValueError):
                continue
            morsel = parsed.get(ACCOUNT_COOKIE)
            if morsel is not None:
                selected.append(morsel)
        if not selected:
            return None, False
        if len(selected) != 1:
            raise HumanAuthError("auth_protocol_invalid")
        cookie = selected[0]
        if cookie["domain"] or cookie["path"] != "/" or not cookie["secure"] or not cookie["httponly"]:
            raise HumanAuthError("auth_protocol_invalid")
        expires = None
        if cookie["expires"]:
            try:
                expires = parsedate_to_datetime(cookie["expires"])
                if expires.tzinfo is None:
                    expires = expires.replace(tzinfo=timezone.utc)
            except (TypeError, ValueError, OverflowError):
                raise HumanAuthError("auth_protocol_invalid") from None
        if cookie["max-age"]:
            try:
                max_age = int(cookie["max-age"])
            except ValueError:
                raise HumanAuthError("auth_protocol_invalid") from None
            if max_age <= 0:
                return None, True
        if cookie.value == "" or expires is not None and expires <= datetime.now(timezone.utc):
            return None, True
        if len(cookie.value) > MAX_COOKIE_CHARS:
            raise HumanAuthError("auth_protocol_invalid")
        if any(ch.isspace() or ch in ";,\r\n" for ch in cookie.value):
            raise HumanAuthError("auth_protocol_invalid")
        return cookie.value, False

    @staticmethod
    def _verified_account(response: "_AccountResponse", expected_user_id: str | None = None) -> dict[str, str]:
        if response.status != 200 or response.value.get("authenticated") is not True:
            if response.status in {401, 403} or response.value.get("authenticated") is False:
                raise HumanAuthError("auth_session_expired")
            if response.status >= 500:
                raise HumanAuthError("auth_session_unavailable")
            raise HumanAuthError("auth_session_not_confirmed")
        user = response.value.get("user")
        user_id = user.get("id") if isinstance(user, dict) else None
        csrf = response.value.get("csrfToken")
        if not isinstance(user_id, str) or UUID_RE.fullmatch(user_id) is None or not isinstance(csrf, str) or CSRF_TOKEN_RE.fullmatch(csrf) is None:
            raise HumanAuthError("auth_protocol_invalid")
        if expected_user_id is not None and user_id != expected_user_id:
            raise HumanAuthError("auth_account_changed")
        return {"id": user_id, "csrf_token": csrf}

    @staticmethod
    def _raise_signin_failure(response: "_AccountResponse") -> None:
        if response.status == 200 and response.value.get("authenticated") is True:
            return
        if response.value.get("mfaRequired") is True:
            raise HumanAuthError("auth_mfa_required")
        code = response.value.get("error")
        if response.status == 429 or code == "AUTH_RATE_LIMITED":
            raise HumanAuthError("auth_rate_limited")
        if code in {"AUTH_EMAIL_UNCONFIRMED", "AUTH_EMAIL_NOT_CONFIRMED", "email_not_confirmed"}:
            raise HumanAuthError("auth_email_unconfirmed")
        if response.status in {401, 403} or code == "AUTH_INVALID_CREDENTIALS":
            raise HumanAuthError("auth_credentials_rejected")
        if response.status >= 500 or code in {"AUTH_CLOUDFLARE_UNAVAILABLE", "AUTH_SESSION_VERIFICATION_UNAVAILABLE", "AUTH_TIMEOUT"}:
            raise HumanAuthError("auth_service_unavailable")
        raise HumanAuthError("auth_signin_failed")

    def start_sign_in(self, config_path: Path) -> dict[str, Any]:
        """Start at most one bounded browser broker for this configured state root."""
        self.store._reject_reparse_path()
        self.settings.state_root.mkdir(parents=True, exist_ok=True)
        broker = self.settings.state_root / "guth-plugin-login.json"
        existing = self._broker_record(broker)
        if existing:
            if existing["login_url"]:
                return {"state": "SIGN_IN_REQUIRED", "login_url": existing["login_url"], "instructions": "Open the existing Guth Plugin sign-in page. Enter credentials there only."}
            return {"state": "SIGN_IN_ALREADY_STARTING", "instructions": "A Guth Plugin sign-in page is already starting for this host."}
        nonce = secrets.token_urlsafe(24)
        initial = {"nonce": nonce, "expires_at": int(time.time()) + self.settings.idle_seconds, "login_url": None}
        try:
            descriptor = os.open(broker, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except FileExistsError:
            existing = self._broker_record(broker)
            if existing and existing["login_url"]:
                return {"state": "SIGN_IN_REQUIRED", "login_url": existing["login_url"], "instructions": "Open the existing Guth Plugin sign-in page. Enter credentials there only."}
            return {"state": "SIGN_IN_ALREADY_STARTING", "instructions": "A Guth Plugin sign-in page is already starting for this host."}
        try:
            with os.fdopen(descriptor, "w", encoding="utf-8") as out:
                json.dump(initial, out, separators=(",", ":"))
        except OSError:
            try:
                broker.unlink(missing_ok=True)
            except OSError:
                pass
            raise HumanAuthError("auth_login_unavailable") from None
        script = Path(__file__).with_name("human_auth_server.py")
        flags = getattr(subprocess, "CREATE_NO_WINDOW", 0) if os.name == "nt" else 0
        try:
            child = subprocess.Popen(
                [sys.executable, "-u", str(script), "--config", str(config_path), "--broker-file", str(broker), "--broker-nonce", nonce],
                stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, creationflags=flags,
            )
            lines: Queue[bytes] = Queue(maxsize=1)
            threading.Thread(target=lambda: lines.put(child.stdout.readline(1024) if child.stdout else b""), daemon=True).start()
            line = lines.get(timeout=BROKER_START_SECONDS)
            if not line or len(line) >= 1024:
                raise ValueError
            message = json.loads(line.decode("utf-8"))
        except (OSError, ValueError, UnicodeDecodeError, json.JSONDecodeError, Empty):
            self._terminate_owned_broker(child if "child" in locals() else None)
            self._remove_broker(broker, nonce)
            raise HumanAuthError("auth_login_unavailable") from None
        if not isinstance(message, dict) or not self._valid_login_url(message.get("login_url")):
            self._terminate_owned_broker(child)
            self._remove_broker(broker, nonce)
            raise HumanAuthError("auth_login_unavailable")
        initial["login_url"] = message["login_url"]
        try:
            self._write_broker(broker, initial, nonce)
        except (OSError, ValueError):
            self._terminate_owned_broker(child)
            self._remove_broker(broker, nonce)
            raise HumanAuthError("auth_login_unavailable") from None
        return {"state": "SIGN_IN_REQUIRED", "login_url": message["login_url"], "instructions": "Open the Guth Plugin sign-in page and enter your credentials there only."}

    def _broker_record(self, broker: Path) -> dict[str, Any] | None:
        if not broker.exists():
            return None
        try:
            if broker.is_symlink() or not broker.is_file() or broker.stat().st_size > 2048:
                raise ValueError
            value = json.loads(broker.read_text(encoding="utf-8"))
            if (not isinstance(value, dict) or set(value) != {"nonce", "expires_at", "login_url"}
                    or not isinstance(value["nonce"], str) or not isinstance(value["expires_at"], int)
                    or value["login_url"] is not None and not self._valid_login_url(value["login_url"])):
                raise ValueError
            if value["expires_at"] < time.time():
                broker.unlink()
                return None
            return value
        except (OSError, ValueError, json.JSONDecodeError):
            raise HumanAuthError("auth_login_unavailable") from None

    @staticmethod
    def _write_broker(broker: Path, value: dict[str, Any], nonce: str) -> None:
        if broker.is_symlink() or not broker.is_file():
            raise OSError("broker is not a regular file")
        current = json.loads(broker.read_text(encoding="utf-8"))
        if not isinstance(current, dict) or current.get("nonce") != nonce:
            raise OSError("broker ownership changed")
        temporary = broker.with_name(".guth-broker-" + secrets.token_hex(12))
        try:
            with temporary.open("x", encoding="utf-8") as out:
                json.dump(value, out, separators=(",", ":"))
            os.replace(temporary, broker)
        finally:
            try:
                temporary.unlink(missing_ok=True)
            except OSError:
                pass

    @staticmethod
    def _terminate_owned_broker(child) -> None:
        if child is None or child.poll() is not None:
            return
        try:
            child.terminate()
            child.wait(timeout=2)
        except (OSError, subprocess.TimeoutExpired):
            try:
                child.kill()
            except OSError:
                pass

    @staticmethod
    def _remove_broker(broker: Path, nonce: str) -> None:
        try:
            value = json.loads(broker.read_text(encoding="utf-8"))
            if isinstance(value, dict) and value.get("nonce") == nonce:
                broker.unlink(missing_ok=True)
        except (OSError, ValueError, json.JSONDecodeError):
            pass

    @staticmethod
    def _valid_login_url(value: Any) -> bool:
        if not isinstance(value, str) or len(value) > 128:
            return False
        try:
            parsed = urlsplit(value)
            return (parsed.scheme == "http" and parsed.hostname == "127.0.0.1" and parsed.username is None
                    and parsed.password is None and parsed.port is not None and 1 <= parsed.port <= 65535
                    and parsed.path == "/" and not parsed.query and not parsed.fragment)
        except ValueError:
            return False


@dataclass(frozen=True)
class _AccountResponse:
    status: int
    value: dict[str, Any]
    cookie: str | None
    cookie_deleted: bool = False
