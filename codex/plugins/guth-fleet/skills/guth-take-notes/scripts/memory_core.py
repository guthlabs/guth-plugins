#!/usr/bin/env python3
"""Deterministic core for the noncanonical Guth Take Notes pilot.

The module is intentionally standard-library only.  It stores one append-only
transaction per logical operation and derives every readable view from that
ledger.  It does not perform external effects or confer authority.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import re
import tempfile
import time
import unicodedata
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Iterable


SCHEMA_VERSION = "0.2"
AUTHORITY = "NONE"
EFFECT_CEILING = "READ_DRAFT_ONLY"
GENESIS_HASH = "0" * 64
MAX_DAILY_CAPTURES = 20

AUTO_CATEGORIES = {
    "decision_correction",
    "commitment_deadline",
    "project_owner",
    "durable_preference",
    "unresolved_blocker",
    "contradiction",
    "source_receipt_pointer",
    "distinctive_idea",
}
ALL_CATEGORIES = AUTO_CATEGORIES | {"general_note"}
EXPLICIT_TRIGGERS = {
    "bank this",
    "take note",
    "remember this",
    "this matters",
    "new idea",
    "decision",
    "put this on the calendar",
    "put this on the backlog",
    "founder correction",
    "correction",
}
ROUTE_TRANSITIONS = {
    ("ACTIVE", "FADING"),
    ("FADING", "TIP"),
    ("TIP", "DORMANT"),
    ("DORMANT", "REACTIVATED"),
    ("REACTIVATED", "ACTIVE"),
    ("REACTIVATED", "FADING"),
}
ROUTE_STATES = {"ACTIVE", "FADING", "TIP", "DORMANT", "REACTIVATED"}
VERIFICATION_STATES = {
    "UNVERIFIED",
    "ATTRIBUTED_ASSERTION",
    "VERIFIED",
    "CONTRADICTED",
    "WITHHELD",
}
ADOPTION_STATES = {"NOT_ADOPTED", "PROPOSED", "ADOPTED", "SUPERSEDED", "WITHDRAWN"}
SOURCE_STATES = {"ELIGIBLE", "QUARANTINED", "WITHDRAWN", "MISSING"}
LINK_TYPES = {
    "EVIDENCE_FOR",
    "DERIVED_AS",
    "CONTRADICTS",
    "CORRECTS",
    "DEPENDS_ON",
    "PART_OF",
    "RELATES_TO",
    "PROJECTS_TO_BACKLOG",
    "PROJECTS_TO_CALENDAR",
    "CHRONOLOGY_NEIGHBOR",
    "REGISTRY_NOMINATES",
}
REGISTRY_TYPES = {
    "FORD_VISION",
    "NAMESPACE",
    "PRODUCT",
    "STANDARD",
    "EXPERIMENT",
    "PUBLICATION",
    "IP_LEAD",
    "BACKLOG_SPARK",
}
REGISTRY_NOMINATION_MODES = {"EXPLICIT_USER", "EXPLICIT_NOTE_SESSION_AUTO"}
REGISTRY_EVIDENCE_METHODS = {"DIRECT_TEXT", "SOURCE_TRANSCRIPTION"}
RECORD_PREFIXES = (
    "EV-",
    "NTE-",
    "NOTE-",
    "IDEA-",
    "KID-",
    "RGN-",
    "LNK-",
    "RTE-",
    "RCP-",
)
HIDDEN_ID_RE = re.compile(
    r"(?i)(?:EV|NTE|NOTE|IDEA|KID|RGN|LNK|RTE|RCP)-[a-z0-9]{6,}"
)
HEX64_RE = re.compile(r"^[0-9a-f]{64}$")
SECRET_PATTERNS = (
    re.compile(r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----", re.I),
    re.compile(r"\b(?:sk|rk|pk|ghp|github_pat|xox[baprs])[-_][A-Za-z0-9_-]{12,}\b"),
    re.compile(
        r"(?i)\b(?:password|passphrase|api[_ -]?key|access[_ -]?token|"
        r"refresh[_ -]?token|client[_ -]?secret|recovery[_ -]?code)\b"
        r"\s*(?:is|=|:)\s*\S+"
    ),
    re.compile(r"\b\d{3}-\d{2}-\d{4}\b"),
    re.compile(
        r"(?i)\b(?:routing|account|card)\s*(?:number|no\.?|#)?\s*(?:is|=|:)?\s*"
        r"(?:\d[ -]?){9,19}\b"
    ),
)


class PilotError(Exception):
    """A fail-closed validation or policy error."""


class PrivateInputError(PilotError):
    """A privacy failure whose message must not echo input."""


@dataclass(frozen=True)
class LedgerView:
    transactions: list[dict[str, Any]]
    records: list[dict[str, Any]]
    head_hash: str


def canonical_json(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def sha256_text(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def hash_object(value: Any) -> str:
    return sha256_text(canonical_json(value))


def stable_id(prefix: str, *parts: Any) -> str:
    digest = hash_object(parts)[:20].upper()
    return f"{prefix}{digest}"


def parse_iso8601(value: str, field: str) -> datetime:
    if not isinstance(value, str) or not value:
        raise PilotError(f"{field} must be a non-empty ISO-8601 timestamp")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise PilotError(f"{field} is not valid ISO-8601") from exc
    if parsed.tzinfo is None:
        raise PilotError(f"{field} must include a timezone")
    return parsed


def require_string(value: Any, field: str, *, maximum: int = 4096) -> str:
    if not isinstance(value, str) or not value.strip():
        raise PilotError(f"{field} must be a non-empty string")
    value = value.strip()
    if len(value) > maximum:
        raise PilotError(f"{field} exceeds {maximum} characters")
    return value


def contains_secret(texts: Iterable[str]) -> bool:
    joined = "\n".join(texts)
    return any(pattern.search(joined) for pattern in SECRET_PATTERNS)


def normalize_registry_term(value: str) -> str:
    normalized = unicodedata.normalize("NFKC", value).casefold()
    return " ".join(normalized.split())


def authority_fields() -> dict[str, str]:
    return {"authority": AUTHORITY, "effect_ceiling": EFFECT_CEILING}


def validate_source(source: Any) -> dict[str, Any]:
    if not isinstance(source, dict):
        raise PilotError("source must be an object")
    result = {
        "source_id": require_string(source.get("source_id"), "source.source_id", maximum=128),
        "version": require_string(source.get("version"), "source.version", maximum=256),
        "sha256": require_string(source.get("sha256"), "source.sha256", maximum=64),
        "locator": require_string(source.get("locator"), "source.locator", maximum=2048),
        "span": source.get("span"),
        "event_time": require_string(source.get("event_time"), "source.event_time", maximum=64),
        "observed_time": require_string(
            source.get("observed_time"), "source.observed_time", maximum=64
        ),
    }
    if not HEX64_RE.fullmatch(result["sha256"]):
        raise PilotError("source.sha256 must be 64 lowercase hexadecimal characters")
    if not isinstance(result["span"], dict):
        raise PilotError("source.span must be an object")
    span_kind = require_string(result["span"].get("kind"), "source.span.kind", maximum=32)
    if span_kind not in {"sequence", "line", "byte", "page", "fixture"}:
        raise PilotError("source.span.kind is unsupported")
    start = result["span"].get("start")
    end = result["span"].get("end")
    if not isinstance(start, int) or not isinstance(end, int) or start < 0 or end < start:
        raise PilotError("source.span start/end must be ordered non-negative integers")
    result["span"] = {"kind": span_kind, "start": start, "end": end}
    parse_iso8601(result["event_time"], "source.event_time")
    parse_iso8601(result["observed_time"], "source.observed_time")
    return result


def validate_capture_input(raw: Any) -> dict[str, Any]:
    if not isinstance(raw, dict) or raw.get("operation") != "capture":
        raise PilotError("input operation must be capture")
    mode = require_string(raw.get("mode"), "mode", maximum=16).lower()
    if mode not in {"explicit", "auto"}:
        raise PilotError("mode must be explicit or auto")
    trigger = require_string(raw.get("trigger"), "trigger", maximum=128).lower()
    category = require_string(raw.get("category"), "category", maximum=64).lower()
    if category not in ALL_CATEGORIES:
        raise PilotError("category is not permitted")
    if mode == "auto" and category not in AUTO_CATEGORIES:
        raise PilotError("automatic capture category is not permitted")
    if mode == "explicit" and trigger not in EXPLICIT_TRIGGERS:
        raise PilotError("explicit trigger is not recognized")
    note_type = require_string(raw.get("note_type"), "note_type", maximum=8).upper()
    if note_type not in {"NOTE", "IDEA"}:
        raise PilotError("note_type must be NOTE or IDEA")
    if category == "distinctive_idea" and note_type != "IDEA":
        raise PilotError("distinctive_idea requires note_type IDEA")

    request_id = require_string(raw.get("request_id"), "request_id", maximum=128)
    actor = require_string(raw.get("actor"), "actor", maximum=128)
    tenant_id = require_string(raw.get("tenant_id"), "tenant_id", maximum=128)
    namespace = require_string(raw.get("namespace"), "namespace", maximum=256)
    verbatim = require_string(raw.get("verbatim"), "verbatim", maximum=20000)
    short_note = require_string(raw.get("short_note"), "short_note", maximum=512)
    sensitivity = require_string(raw.get("sensitivity"), "sensitivity", maximum=32).upper()
    if sensitivity not in {"PUBLIC", "INTERNAL", "RESTRICTED"}:
        raise PilotError("sensitivity is unsupported")
    if raw.get("contains_secret") is not False:
        raise PrivateInputError("capture refused by privacy policy")
    if raw.get("third_party_private") is not False:
        raise PrivateInputError("capture refused by privacy policy")
    if raw.get("sensitive_intent_inferred", False):
        raise PrivateInputError("capture refused by privacy policy")

    cues_raw = raw.get("cues")
    if not isinstance(cues_raw, list) or not cues_raw or len(cues_raw) > 8:
        raise PilotError("cues must contain one to eight strings")
    cues: list[str] = []
    seen_cues: set[str] = set()
    for index, cue_raw in enumerate(cues_raw):
        cue = require_string(cue_raw, f"cues[{index}]", maximum=64)
        if len(cue.split()) > 6:
            raise PilotError("each cue must contain at most six words")
        if ";" in cue or "\n" in cue or HIDDEN_ID_RE.search(cue):
            raise PilotError("cue contains a forbidden separator or hidden record ID")
        normalized = cue.casefold()
        if normalized in seen_cues:
            raise PilotError("cues must be unique")
        seen_cues.add(normalized)
        cues.append(cue)

    projection_target = require_string(
        raw.get("projection_target", "NONE"), "projection_target", maximum=16
    ).upper()
    if projection_target not in {"NONE", "BACKLOG", "CALENDAR"}:
        raise PilotError("projection_target must be NONE, BACKLOG, or CALENDAR")
    source = validate_source(raw.get("source"))
    if contains_secret([verbatim, short_note, *cues]):
        raise PrivateInputError("capture refused by privacy policy")

    registry_raw = raw.get("registry_nominations", [])
    if not isinstance(registry_raw, list) or len(registry_raw) > 8:
        raise PilotError("registry_nominations must contain at most eight objects")
    if registry_raw and mode != "explicit":
        raise PilotError("registry nominations require an explicit note session")
    registry_nominations: list[dict[str, str]] = []
    seen_registry_keys: set[tuple[str, str]] = set()
    for index, nomination_raw in enumerate(registry_raw):
        if not isinstance(nomination_raw, dict):
            raise PilotError(f"registry_nominations[{index}] must be an object")
        registry_type = require_string(
            nomination_raw.get("registry_type"),
            f"registry_nominations[{index}].registry_type",
            maximum=32,
        ).upper()
        if registry_type not in REGISTRY_TYPES:
            raise PilotError("registry nomination type is not permitted")
        term = require_string(
            nomination_raw.get("term"),
            f"registry_nominations[{index}].term",
            maximum=96,
        )
        normalized_term = normalize_registry_term(term)
        if not normalized_term:
            raise PilotError("registry nomination term normalizes to empty")
        evidence_quote = require_string(
            nomination_raw.get("evidence_quote"),
            f"registry_nominations[{index}].evidence_quote",
            maximum=512,
        )
        if evidence_quote not in verbatim:
            raise PilotError("registry nomination evidence_quote is not literal in verbatim")
        nomination_reason = require_string(
            nomination_raw.get("nomination_reason"),
            f"registry_nominations[{index}].nomination_reason",
            maximum=256,
        )
        nomination_mode = require_string(
            nomination_raw.get("nomination_mode"),
            f"registry_nominations[{index}].nomination_mode",
            maximum=32,
        ).upper()
        if nomination_mode not in REGISTRY_NOMINATION_MODES:
            raise PilotError("registry nomination mode is not permitted")
        evidence_method = require_string(
            nomination_raw.get("evidence_method"),
            f"registry_nominations[{index}].evidence_method",
            maximum=32,
        ).upper()
        if evidence_method not in REGISTRY_EVIDENCE_METHODS:
            raise PilotError("registry nomination evidence method is not permitted")
        if nomination_raw.get("external_ownership_claim", False):
            raise PilotError("registry nomination cannot claim external ownership or availability")
        registry_key = (registry_type, normalized_term)
        if registry_key in seen_registry_keys:
            raise PilotError("duplicate registry nomination in one capture")
        seen_registry_keys.add(registry_key)
        registry_nominations.append(
            {
                "registry_type": registry_type,
                "term": term,
                "normalized_term": normalized_term,
                "evidence_quote": evidence_quote,
                "nomination_reason": nomination_reason,
                "nomination_mode": nomination_mode,
                "evidence_method": evidence_method,
            }
        )

    return {
        "operation": "capture",
        "request_id": request_id,
        "mode": mode,
        "trigger": trigger,
        "actor": actor,
        "tenant_id": tenant_id,
        "namespace": namespace,
        "category": category,
        "note_type": note_type,
        "verbatim": verbatim,
        "short_note": short_note,
        "cues": cues,
        "source": source,
        "sensitivity": sensitivity,
        "contains_secret": False,
        "third_party_private": False,
        "generation_anchor": bool(raw.get("generation_anchor", False)),
        "projection_target": projection_target,
        "registry_nominations": registry_nominations,
    }


def capture_fingerprint(capture: dict[str, Any]) -> str:
    without_request = {key: value for key, value in capture.items() if key != "request_id"}
    if not without_request.get("registry_nominations"):
        without_request.pop("registry_nominations", None)
    return hash_object(without_request)


def record_base(
    record_type: str,
    record_id: str,
    *,
    tenant_id: str,
    namespace: str,
    sensitivity: str,
) -> dict[str, Any]:
    return {
        "record_type": record_type,
        "id": record_id,
        "schema_version": SCHEMA_VERSION,
        "tenant_id": tenant_id,
        "namespace": namespace,
        "sensitivity": sensitivity,
        **authority_fields(),
    }


def build_capture_records(
    capture: dict[str, Any],
    fingerprint: str,
    previous_card: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    source = capture["source"]
    common = {
        "tenant_id": capture["tenant_id"],
        "namespace": capture["namespace"],
        "sensitivity": capture["sensitivity"],
    }
    evidence_id = stable_id("EV-", source["source_id"], source["version"], source["sha256"], source["span"])
    note_event_id = stable_id("NTE-", capture["request_id"], fingerprint)
    note_prefix = f"{capture['note_type']}-"
    note_id = stable_id(note_prefix, evidence_id, capture["short_note"], capture["category"])
    card_id = stable_id("KID-", note_id, capture["namespace"])
    evidence = {
        **record_base("EV", evidence_id, **common),
        **source,
        "ingested_time": source["observed_time"],
        "verbatim": capture["verbatim"],
        "verbatim_sha256": sha256_text(capture["verbatim"]),
        "source_eligibility": "ELIGIBLE",
    }
    note_event = {
        **record_base("NTE", note_event_id, **common),
        "evidence_id": evidence_id,
        "trigger": capture["trigger"],
        "actor": capture["actor"],
        "mode": capture["mode"],
        "category": capture["category"],
        "verbatim_sha256": evidence["verbatim_sha256"],
        "short_note": capture["short_note"],
        "status": "NEEDS_REVIEW",
        "event_time": source["event_time"],
        "observed_time": source["observed_time"],
    }
    note = {
        **record_base(capture["note_type"], note_id, **common),
        "version": 1,
        "evidence_ids": [evidence_id],
        "note_event_ids": [note_event_id],
        "text": capture["short_note"],
        "category": capture["category"],
        "status": "NEEDS_REVIEW",
        "verification": "UNVERIFIED",
        "adoption": "NOT_ADOPTED",
        "contradiction": "NONE",
        "source_eligibility": "ELIGIBLE",
        "importance": "UNASSESSED",
        "obligation": "NONE",
        "projection_target": capture["projection_target"],
        "generation_anchor": capture["generation_anchor"],
        "original_event_time": source["event_time"],
    }
    card = {
        **record_base("KID", card_id, **common),
        "statement": capture["short_note"],
        "note_id": note_id,
        "category": capture["category"],
        "status": "NEEDS_REVIEW",
        "verification": "UNVERIFIED",
        "adoption": "NOT_ADOPTED",
        "contradiction": "NONE",
        "source_eligibility": "ELIGIBLE",
        "evidence_ids": [evidence_id],
        "source_chronology": [
            {
                "evidence_id": evidence_id,
                "event_time": source["event_time"],
                "locator": source["locator"],
            }
        ],
        "projection_target": capture["projection_target"],
        "generation_anchor": capture["generation_anchor"],
    }
    registry_nominations = []
    for nomination in capture["registry_nominations"]:
        registry_id = stable_id(
            "RGN-",
            evidence_id,
            nomination["registry_type"],
            nomination["normalized_term"],
            nomination["evidence_quote"],
        )
        registry_nominations.append(
            {
                **record_base("RGN", registry_id, **common),
                "registry_type": nomination["registry_type"],
                "term": nomination["term"],
                "normalized_term": nomination["normalized_term"],
                "evidence_quote": nomination["evidence_quote"],
                "evidence_quote_sha256": sha256_text(nomination["evidence_quote"]),
                "nomination_reason": nomination["nomination_reason"],
                "nomination_mode": nomination["nomination_mode"],
                "evidence_method": nomination["evidence_method"],
                "evidence_id": evidence_id,
                "note_id": note_id,
                "card_id": card_id,
                "status": "NEEDS_REVIEW",
                "verification": "UNVERIFIED",
                "adoption": "NOT_ADOPTED",
                "scope": "CANDIDATE_ONLY",
                "external_ownership": "UNVERIFIED",
                "not_a_product_commitment": True,
                "original_event_time": source["event_time"],
            }
        )
    link_specs = [
        ("EVIDENCE_FOR", evidence_id, card_id),
        ("DERIVED_AS", note_id, card_id),
    ]
    link_specs.extend(
        ("REGISTRY_NOMINATES", registry["id"], card_id)
        for registry in registry_nominations
    )
    if capture["projection_target"] == "BACKLOG":
        link_specs.append(("PROJECTS_TO_BACKLOG", card_id, "projection:backlog"))
    elif capture["projection_target"] == "CALENDAR":
        link_specs.append(("PROJECTS_TO_CALENDAR", card_id, "projection:calendar"))
    if previous_card is not None:
        link_specs.append(("CHRONOLOGY_NEIGHBOR", card_id, previous_card["id"]))
    links = []
    for link_type, from_id, to_id in link_specs:
        link_id = stable_id("LNK-", link_type, from_id, to_id, capture["request_id"])
        links.append(
            {
                **record_base("LNK", link_id, **common),
                "link_type": link_type,
                "from_id": from_id,
                "to_id": to_id,
                "status": "NEEDS_REVIEW",
                "causal_claim": False,
                "original_event_time": source["event_time"],
            }
        )
    routes = []
    for order, cue in enumerate(capture["cues"], start=1):
        route_id = stable_id("RTE-", card_id, cue.casefold(), capture["namespace"])
        routes.append(
            {
                **record_base("RTE", route_id, **common),
                "route_key": route_id,
                "version": 1,
                "cue": cue,
                "card_id": card_id,
                "state": "ACTIVE",
                "transition_time": source["observed_time"],
                "reactivation_time": None,
                "original_event_time": source["event_time"],
                "route_order": order,
                "policy_basis": "INITIAL_EXPLICIT_CAPTURE"
                if capture["mode"] == "explicit"
                else "AUTO_NOMINATION",
                "status": "NEEDS_REVIEW",
            }
        )
    content_binding = hash_object(
        {
            "request_id": capture["request_id"],
            "fingerprint": fingerprint,
            "record_ids": [
                evidence_id,
                note_event_id,
                note_id,
                card_id,
                *[registry["id"] for registry in registry_nominations],
                *[link["id"] for link in links],
                *[route["id"] for route in routes],
            ],
        }
    )
    receipt_id = stable_id("RCP-", capture["request_id"], content_binding)
    receipt = {
        **record_base("RCP", receipt_id, **common),
        "operation": "capture",
        "request_id": capture["request_id"],
        "request_fingerprint": fingerprint,
        "source_sha256": source["sha256"],
        "appended_record_ids": [
            evidence_id,
            note_event_id,
            note_id,
            card_id,
            *[registry["id"] for registry in registry_nominations],
            *[link["id"] for link in links],
            *[route["id"] for route in routes],
        ],
        "transaction_content_sha256": content_binding,
        "transaction_sha256": "PARENT_TRANSACTION_SHA256",
        "result": "NEEDS_REVIEW",
    }
    return [
        evidence,
        note_event,
        note,
        card,
        *registry_nominations,
        *links,
        *routes,
        receipt,
    ]


def validate_transaction(transaction: Any, expected_sequence: int, previous_hash: str) -> None:
    if not isinstance(transaction, dict):
        raise PilotError(f"ledger transaction {expected_sequence} is not an object")
    stored_hash = transaction.get("transaction_sha256")
    if not isinstance(stored_hash, str) or not HEX64_RE.fullmatch(stored_hash):
        raise PilotError(f"ledger transaction {expected_sequence} has an invalid hash")
    unsigned = {key: value for key, value in transaction.items() if key != "transaction_sha256"}
    if hash_object(unsigned) != stored_hash:
        raise PilotError(f"ledger transaction {expected_sequence} hash mismatch")
    if transaction.get("sequence") != expected_sequence:
        raise PilotError(f"ledger transaction sequence {expected_sequence} is discontinuous")
    if transaction.get("previous_transaction_sha256") != previous_hash:
        raise PilotError(f"ledger transaction {expected_sequence} previous hash mismatch")
    if transaction.get("authority") != AUTHORITY or transaction.get("effect_ceiling") != EFFECT_CEILING:
        raise PilotError(f"ledger transaction {expected_sequence} exceeds pilot authority")
    if not isinstance(transaction.get("records"), list) or not transaction["records"]:
        raise PilotError(f"ledger transaction {expected_sequence} has no records")


def load_ledger(store: Path) -> LedgerView:
    ledger_path = store / "ledger.jsonl"
    if not ledger_path.exists():
        return LedgerView([], [], GENESIS_HASH)
    transactions: list[dict[str, Any]] = []
    records: list[dict[str, Any]] = []
    head = GENESIS_HASH
    with ledger_path.open("r", encoding="utf-8", newline="") as handle:
        for line_number, line in enumerate(handle, start=1):
            if not line.strip():
                raise PilotError(f"ledger contains a blank line at {line_number}")
            try:
                transaction = json.loads(line)
            except json.JSONDecodeError as exc:
                raise PilotError(f"ledger line {line_number} is invalid JSON") from exc
            validate_transaction(transaction, line_number, head)
            transactions.append(transaction)
            records.extend(transaction["records"])
            head = transaction["transaction_sha256"]
    return LedgerView(transactions, records, head)


class ExclusiveLedgerLock:
    def __init__(self, store: Path, timeout_seconds: float = 5.0):
        self.path = store / ".ledger.lock"
        self.timeout_seconds = timeout_seconds
        self.fd: int | None = None

    def __enter__(self) -> "ExclusiveLedgerLock":
        deadline = time.monotonic() + self.timeout_seconds
        self.path.parent.mkdir(parents=True, exist_ok=True)
        while True:
            try:
                self.fd = os.open(str(self.path), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                os.write(self.fd, f"{os.getpid()}\n".encode("ascii"))
                os.fsync(self.fd)
                return self
            except FileExistsError:
                if time.monotonic() >= deadline:
                    raise PilotError("ledger lock is busy")
                time.sleep(0.05)

    def __exit__(self, exc_type: Any, exc: Any, traceback: Any) -> None:
        if self.fd is not None:
            os.close(self.fd)
            self.fd = None
        try:
            self.path.unlink()
        except FileNotFoundError:
            pass


def append_transaction(store: Path, unsigned_transaction: dict[str, Any]) -> dict[str, Any]:
    transaction = dict(unsigned_transaction)
    transaction["transaction_sha256"] = hash_object(unsigned_transaction)
    ledger_path = store / "ledger.jsonl"
    store.mkdir(parents=True, exist_ok=True)
    encoded = (canonical_json(transaction) + "\n").encode("utf-8")
    with ledger_path.open("ab") as handle:
        handle.write(encoded)
        handle.flush()
        os.fsync(handle.fileno())
    return transaction


def prepare_capture_transaction(
    capture: dict[str, Any], view: LedgerView
) -> tuple[str, dict[str, Any] | None, dict[str, Any] | None]:
    fingerprint = capture_fingerprint(capture)
    for transaction in view.transactions:
        if transaction["request_id"] == capture["request_id"]:
            if transaction["request_fingerprint"] != fingerprint:
                raise PilotError("request_id was already used with different content")
            return "DUPLICATE", transaction, None
        if (
            transaction.get("operation") == "capture"
            and transaction.get("request_fingerprint") == fingerprint
        ):
            return "DUPLICATE", transaction, None

    capture_day = capture["source"]["observed_time"][:10]
    count = 0
    for transaction in view.transactions:
        if (
            transaction.get("operation") == "capture"
            and transaction.get("actor") == capture["actor"]
            and transaction.get("tenant_id") == capture["tenant_id"]
            and transaction.get("namespace") == capture["namespace"]
            and str(transaction.get("operation_time", ""))[:10] == capture_day
        ):
            count += 1
    if count >= MAX_DAILY_CAPTURES:
        raise PilotError("deterministic daily capture rate limit reached")

    prior_cards = [
        record
        for record in view.records
        if record.get("record_type") == "KID"
        and record.get("tenant_id") == capture["tenant_id"]
        and record.get("namespace") == capture["namespace"]
        and record["source_chronology"][0]["event_time"]
        <= capture["source"]["event_time"]
    ]
    previous_card = (
        sorted(
            prior_cards,
            key=lambda record: (
                record["source_chronology"][0]["event_time"],
                record["id"],
            ),
        )[-1]
        if prior_cards
        else None
    )
    records = build_capture_records(capture, fingerprint, previous_card)
    unsigned = {
        "schema_version": SCHEMA_VERSION,
        "sequence": len(view.transactions) + 1,
        "operation": "capture",
        "request_id": capture["request_id"],
        "request_fingerprint": fingerprint,
        "deduplication_key": fingerprint,
        "previous_transaction_sha256": view.head_hash,
        "operation_time": capture["source"]["observed_time"],
        "actor": capture["actor"],
        "tenant_id": capture["tenant_id"],
        "namespace": capture["namespace"],
        "records": records,
        **authority_fields(),
    }
    return "APPEND", None, unsigned


def latest_routes(records: Iterable[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    latest: dict[str, dict[str, Any]] = {}
    for record in records:
        if record.get("record_type") != "RTE":
            continue
        route_key = record["route_key"]
        current = latest.get(route_key)
        if current is None or record["version"] > current["version"]:
            latest[route_key] = record
    return latest


def prepare_route_transition(
    raw: Any, view: LedgerView
) -> tuple[str, dict[str, Any] | None, dict[str, Any] | None]:
    if not isinstance(raw, dict) or raw.get("operation") != "route_transition":
        raise PilotError("input operation must be route_transition")
    request_id = require_string(raw.get("request_id"), "request_id", maximum=128)
    route_key = require_string(raw.get("route_id"), "route_id", maximum=64)
    from_state = require_string(raw.get("from_state"), "from_state", maximum=16).upper()
    to_state = require_string(raw.get("to_state"), "to_state", maximum=16).upper()
    transition_time = require_string(raw.get("transition_time"), "transition_time", maximum=64)
    parse_iso8601(transition_time, "transition_time")
    actor = require_string(raw.get("actor"), "actor", maximum=128)
    tenant_id = require_string(raw.get("tenant_id"), "tenant_id", maximum=128)
    namespace = require_string(raw.get("namespace"), "namespace", maximum=256)
    reason = require_string(raw.get("reason"), "reason", maximum=256)
    if (from_state, to_state) not in ROUTE_TRANSITIONS:
        raise PilotError("route transition is not permitted")
    routes = latest_routes(view.records)
    current = routes.get(route_key)
    if current is None:
        raise PilotError("route does not exist")
    if current["tenant_id"] != tenant_id or current["namespace"] != namespace:
        raise PilotError("route is outside the requested tenant or namespace")
    if current["state"] != from_state:
        raise PilotError("from_state does not match current deterministic state")
    normalized = {
        "operation": "route_transition",
        "request_id": request_id,
        "route_id": route_key,
        "from_state": from_state,
        "to_state": to_state,
        "transition_time": transition_time,
        "actor": actor,
        "tenant_id": tenant_id,
        "namespace": namespace,
        "reason": reason,
    }
    fingerprint = hash_object({key: value for key, value in normalized.items() if key != "request_id"})
    for transaction in view.transactions:
        if transaction["request_id"] == request_id:
            if transaction["request_fingerprint"] != fingerprint:
                raise PilotError("request_id was already used with different content")
            return "DUPLICATE", transaction, None

    new_route_id = stable_id(
        "RTE-", route_key, current["version"] + 1, from_state, to_state, transition_time
    )
    route = {
        **record_base(
            "RTE",
            new_route_id,
            tenant_id=tenant_id,
            namespace=namespace,
            sensitivity=current["sensitivity"],
        ),
        "route_key": route_key,
        "version": current["version"] + 1,
        "supersedes_id": current["id"],
        "cue": current["cue"],
        "card_id": current["card_id"],
        "state": to_state,
        "transition_time": transition_time,
        "reactivation_time": transition_time if to_state == "REACTIVATED" else current.get("reactivation_time"),
        "original_event_time": current["original_event_time"],
        "route_order": current["route_order"],
        "policy_basis": reason,
        "status": "NEEDS_REVIEW",
    }
    content_binding = hash_object(
        {
            "request_id": request_id,
            "fingerprint": fingerprint,
            "route_id": new_route_id,
            "route_key": route_key,
        }
    )
    receipt_id = stable_id("RCP-", request_id, content_binding)
    receipt = {
        **record_base(
            "RCP",
            receipt_id,
            tenant_id=tenant_id,
            namespace=namespace,
            sensitivity=current["sensitivity"],
        ),
        "operation": "route_transition",
        "request_id": request_id,
        "request_fingerprint": fingerprint,
        "source_sha256": next(
            (
                record["sha256"]
                for record in view.records
                if record.get("record_type") == "EV"
                and record["id"]
                in next(
                    card["evidence_ids"]
                    for card in view.records
                    if card.get("record_type") == "KID" and card["id"] == current["card_id"]
                )
            ),
            GENESIS_HASH,
        ),
        "appended_record_ids": [new_route_id],
        "transaction_content_sha256": content_binding,
        "transaction_sha256": "PARENT_TRANSACTION_SHA256",
        "result": "NEEDS_REVIEW",
    }
    unsigned = {
        "schema_version": SCHEMA_VERSION,
        "sequence": len(view.transactions) + 1,
        "operation": "route_transition",
        "request_id": request_id,
        "request_fingerprint": fingerprint,
        "deduplication_key": fingerprint,
        "previous_transaction_sha256": view.head_hash,
        "operation_time": transition_time,
        "actor": actor,
        "tenant_id": tenant_id,
        "namespace": namespace,
        "records": [route, receipt],
        **authority_fields(),
    }
    return "APPEND", None, unsigned


def jsonl_bytes(records: Iterable[dict[str, Any]]) -> bytes:
    return "".join(canonical_json(record) + "\n" for record in records).encode("utf-8")


def markdown_escape(value: str) -> str:
    return value.replace("|", "\\|").replace("\n", " ")


def estimated_tokens(value: Any) -> int:
    rendered = canonical_json(value)
    return math.ceil(len(rendered) / 4)


def bounded_items(items: list[Any], budget: int) -> list[Any]:
    result: list[Any] = []
    for item in items:
        candidate = result + [item]
        if estimated_tokens(candidate) > budget:
            break
        result = candidate
    return result


def build_hot_start(
    cards: list[dict[str, Any]], routes: dict[str, dict[str, Any]]
) -> dict[str, Any]:
    ordered_cards = sorted(
        cards,
        key=lambda card: (
            card["source_chronology"][0]["event_time"],
            card["id"],
        ),
    )
    ordered_routes = sorted(
        routes.values(),
        key=lambda route: (route["original_event_time"], route["route_order"], route["route_key"]),
    )
    recent_items = [
        {
            "statement": card["statement"],
            "status": card["status"],
            "source": card["source_chronology"][0]["locator"],
        }
        for card in ordered_cards[-12:]
    ]
    objective_items = [
        {
            "statement": card["statement"],
            "category": card["category"],
            "verification": card["verification"],
            "adoption": card["adoption"],
        }
        for card in ordered_cards
        if card["category"] in {"decision_correction", "commitment_deadline", "unresolved_blocker"}
    ]
    route_items = [
        {
            "cue": route["cue"],
            "state": route["state"],
            "original_event_time": route["original_event_time"],
        }
        for route in ordered_routes
        if route["state"] != "DORMANT"
    ]
    anchor_items = [
        {
            "statement": card["statement"],
            "original_event_time": card["source_chronology"][0]["event_time"],
        }
        for card in ordered_cards
        if card.get("generation_anchor")
    ]
    faint_items = [
        {"cue": route["cue"], "state": route["state"]}
        for route in ordered_routes
        if route["state"] in {"FADING", "TIP"}
    ]
    resolver_items = [
        "Resolve literal cues and stable IDs before lexical discovery.",
        "Filter tenant, namespace, sensitivity, verification, contradiction, withdrawal, and quarantine.",
        "Return RESOLVED, AMBIGUOUS, WITHHELD, or NOT_FOUND with exact evidence.",
        "Memory, salience, notes, and confidence never create authority.",
    ]
    specs = [
        ("recent_tail_and_closeout", 1600, recent_items),
        ("active_objectives_obligations_laws", 1100, objective_items),
        ("active_cue_routes", 1000, route_items),
        ("identity_generation_anchors", 650, anchor_items),
        ("faint_old_leads", 350, faint_items),
        ("resolver_instructions", 300, resolver_items),
    ]
    sections: dict[str, Any] = {}
    total = 0
    for name, budget, items in specs:
        content = bounded_items(items, budget)
        estimate = estimated_tokens(content)
        sections[name] = {
            "budget_tokens": budget,
            "estimated_tokens": estimate,
            "content": content,
        }
        total += estimate
    return {
        "schema_version": SCHEMA_VERSION,
        "status": "NONCANONICAL_LOCAL_PILOT",
        **authority_fields(),
        "maximum_tokens": 5000,
        "estimated_tokens": total,
        "boot_generation_window": 2,
        "full_history_traversal": "SEPARATE_AUTHORITY_NULL_CANDIDATES_ONLY",
        "sections": sections,
    }


PROJECTION_NAMES = (
    "sources.jsonl",
    "note-events.jsonl",
    "notes.jsonl",
    "cards.jsonl",
    "registry-nominations.jsonl",
    "registry-index.json",
    "registry-index.md",
    "links.jsonl",
    "routes.jsonl",
    "receipts.jsonl",
    "clipboard.md",
    "remembrance-string.txt",
    "closeout.md",
    "hot-start.json",
    "projection-manifest.json",
)


def build_projection_payloads(view: LedgerView) -> dict[str, bytes]:
    by_type: dict[str, list[dict[str, Any]]] = {}
    receipts: list[dict[str, Any]] = []
    transaction_hash_by_record: dict[str, str] = {}
    for transaction in view.transactions:
        for record in transaction["records"]:
            by_type.setdefault(record["record_type"], []).append(record)
            transaction_hash_by_record[record["id"]] = transaction["transaction_sha256"]
    for receipt in by_type.get("RCP", []):
        projected = dict(receipt)
        projected["transaction_sha256"] = transaction_hash_by_record[receipt["id"]]
        receipts.append(projected)
    notes = by_type.get("NOTE", []) + by_type.get("IDEA", [])
    notes.sort(key=lambda record: (record["original_event_time"], record["id"]))
    cards = sorted(
        by_type.get("KID", []),
        key=lambda record: (record["source_chronology"][0]["event_time"], record["id"]),
    )
    routes_all = by_type.get("RTE", [])
    registry_nominations = sorted(
        by_type.get("RGN", []),
        key=lambda record: (
            record["registry_type"],
            record["normalized_term"],
            record["original_event_time"],
            record["id"],
        ),
    )
    registry_groups: dict[tuple[str, str], list[dict[str, Any]]] = {}
    for nomination in registry_nominations:
        registry_groups.setdefault(
            (nomination["registry_type"], nomination["normalized_term"]), []
        ).append(nomination)
    registry_entries = []
    for (registry_type, normalized_term), nominations in sorted(registry_groups.items()):
        registry_entries.append(
            {
                "registry_type": registry_type,
                "normalized_term": normalized_term,
                "display_terms": sorted({item["term"] for item in nominations}),
                "nomination_ids": [item["id"] for item in nominations],
                "evidence_ids": [item["evidence_id"] for item in nominations],
                "card_ids": [item["card_id"] for item in nominations],
                "source_locators": [
                    next(
                        record["locator"]
                        for record in by_type.get("EV", [])
                        if record["id"] == item["evidence_id"]
                    )
                    for item in nominations
                ],
                "status": "NEEDS_REVIEW",
                "verification": "UNVERIFIED",
                "adoption": "NOT_ADOPTED",
                "scope": "CANDIDATE_ONLY",
                **authority_fields(),
            }
        )
    registry_index = {
        "schema_version": SCHEMA_VERSION,
        "status": "NONCANONICAL_LOCAL_PILOT",
        "entry_count": len(registry_entries),
        "nomination_count": len(registry_nominations),
        "entries": registry_entries,
        **authority_fields(),
    }
    routes_current = latest_routes(routes_all)
    ordered_routes = sorted(
        routes_current.values(),
        key=lambda route: (route["original_event_time"], route["route_order"], route["route_key"]),
    )
    payloads: dict[str, bytes] = {
        "sources.jsonl": jsonl_bytes(by_type.get("EV", [])),
        "note-events.jsonl": jsonl_bytes(by_type.get("NTE", [])),
        "notes.jsonl": jsonl_bytes(notes),
        "cards.jsonl": jsonl_bytes(cards),
        "registry-nominations.jsonl": jsonl_bytes(registry_nominations),
        "registry-index.json": (
            json.dumps(registry_index, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
        ).encode("utf-8"),
        "links.jsonl": jsonl_bytes(by_type.get("LNK", [])),
        "routes.jsonl": jsonl_bytes(routes_all),
        "receipts.jsonl": jsonl_bytes(receipts),
    }
    registry_markdown = [
        "# Pilot idea registries",
        "",
        "Status: `NONCANONICAL / NEEDS_REVIEW / UNVERIFIED / NOT_ADOPTED / NONE`",
        "",
        "A registry entry is a source-linked nomination, not ownership, availability, priority, commitment, or adoption.",
        "",
    ]
    for registry_type in sorted(REGISTRY_TYPES):
        entries = [
            entry for entry in registry_entries if entry["registry_type"] == registry_type
        ]
        registry_markdown.extend([f"## {registry_type}", ""])
        if not entries:
            registry_markdown.extend(["_No nominations._", ""])
            continue
        registry_markdown.extend(
            [
                "| Candidate | Evidence nominations | State |",
                "|---|---:|---|",
            ]
        )
        for entry in entries:
            registry_markdown.append(
                f"| {markdown_escape(entry['display_terms'][0])} | "
                f"{len(entry['nomination_ids'])} | NEEDS_REVIEW |"
            )
        registry_markdown.append("")
    payloads["registry-index.md"] = (
        "\n".join(registry_markdown).rstrip() + "\n"
    ).encode("utf-8")
    clipboard_lines = [
        "# Pilot clipboard",
        "",
        "Status: `NONCANONICAL / NEEDS_REVIEW / NONE / READ_DRAFT_ONLY`",
        "",
    ]
    for card in cards[-12:]:
        chronology = card["source_chronology"][0]
        card_registry_types = sorted(
            {
                nomination["registry_type"]
                for nomination in registry_nominations
                if nomination["card_id"] == card["id"]
            }
        )
        clipboard_lines.extend(
            [
                f"- {markdown_escape(card['statement'])}",
                f"  - Card: `{card['id']}`; verification: `{card['verification']}`; adoption: `{card['adoption']}`",
                f"  - Source: `{markdown_escape(chronology['locator'])}` at `{chronology['event_time']}`",
                f"  - Evidence: `{card['evidence_ids'][0]}`",
                f"  - Registry nominations: `{', '.join(card_registry_types) if card_registry_types else 'NONE'}`",
            ]
        )
    payloads["clipboard.md"] = ("\n".join(clipboard_lines).rstrip() + "\n").encode("utf-8")
    visible_cues = [route["cue"] for route in ordered_routes if route["state"] != "DORMANT"]
    payloads["remembrance-string.txt"] = ("; ".join(visible_cues) + "\n").encode("utf-8")
    route_counts = {state: 0 for state in sorted(ROUTE_STATES)}
    for route in ordered_routes:
        route_counts[route["state"]] += 1
    closeout_lines = [
        "# Pilot closeout",
        "",
        "This projection does not claim completion, truth, adoption, scheduling, or authority.",
        "",
        f"- Candidate cards requiring review: {len(cards)}",
        f"- Registry nominations requiring review: {len(registry_nominations)}",
        f"- Ledger transactions: {len(view.transactions)}",
        f"- Ledger head SHA-256: `{view.head_hash}`",
        f"- Route states: `{canonical_json(route_counts)}`",
        "- Authority: `NONE`",
        "- Effect ceiling: `READ_DRAFT_ONLY`",
    ]
    payloads["closeout.md"] = ("\n".join(closeout_lines) + "\n").encode("utf-8")
    hot_start = build_hot_start(cards, routes_current)
    payloads["hot-start.json"] = (
        json.dumps(hot_start, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    ).encode("utf-8")
    manifest_entries = {
        name: {"sha256": sha256_bytes(content), "bytes": len(content)}
        for name, content in sorted(payloads.items())
    }
    manifest = {
        "schema_version": SCHEMA_VERSION,
        "status": "NONCANONICAL_LOCAL_PILOT",
        "ledger_head_sha256": view.head_hash,
        "transaction_count": len(view.transactions),
        "record_count": len(view.records),
        "files": manifest_entries,
        **authority_fields(),
    }
    payloads["projection-manifest.json"] = (
        json.dumps(manifest, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    ).encode("utf-8")
    return payloads


def atomic_write(path: Path, content: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary_name = tempfile.mkstemp(prefix=f".{path.name}.", dir=str(path.parent))
    temporary = Path(temporary_name)
    try:
        with os.fdopen(descriptor, "wb") as handle:
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, path)
    finally:
        if temporary.exists():
            temporary.unlink()


def write_projections(store: Path, payloads: dict[str, bytes]) -> None:
    for name in PROJECTION_NAMES:
        atomic_write(store / name, payloads[name])


def find_record(records: Iterable[dict[str, Any]], record_id: str) -> dict[str, Any] | None:
    return next((record for record in records if record.get("id") == record_id), None)


def validate_records(view: LedgerView) -> list[str]:
    errors: list[str] = []
    ids: set[str] = set()
    request_ids: set[str] = set()
    records_by_id: dict[str, dict[str, Any]] = {}
    for transaction in view.transactions:
        request_id = transaction.get("request_id")
        if request_id in request_ids:
            errors.append(f"duplicate request_id: {request_id}")
        request_ids.add(request_id)
        if transaction.get("authority") != AUTHORITY or transaction.get("effect_ceiling") != EFFECT_CEILING:
            errors.append(f"transaction {transaction.get('sequence')} authority violation")
        for record in transaction["records"]:
            record_id = record.get("id")
            if not isinstance(record_id, str) or not record_id.startswith(RECORD_PREFIXES):
                errors.append(f"record has invalid ID: {record_id!r}")
                continue
            if record_id in ids:
                errors.append(f"duplicate record ID: {record_id}")
            ids.add(record_id)
            records_by_id[record_id] = record
            expected_prefix = f"{record.get('record_type')}-"
            if not record_id.startswith(expected_prefix):
                errors.append(f"prefix/type mismatch: {record_id}")
            for field in ("tenant_id", "namespace", "sensitivity"):
                if not isinstance(record.get(field), str) or not record[field]:
                    errors.append(f"{record_id} missing {field}")
            if record.get("authority") != AUTHORITY or record.get("effect_ceiling") != EFFECT_CEILING:
                errors.append(f"{record_id} authority violation")
    for record in view.records:
        record_id = record.get("id", "<unknown>")
        record_type = record.get("record_type")
        if record_type == "EV":
            if not HEX64_RE.fullmatch(str(record.get("sha256", ""))):
                errors.append(f"{record_id} invalid source hash")
            if record.get("source_eligibility") not in SOURCE_STATES:
                errors.append(f"{record_id} invalid source eligibility")
            if record.get("verbatim_sha256") != sha256_text(str(record.get("verbatim", ""))):
                errors.append(f"{record_id} verbatim hash mismatch")
            if contains_secret([str(record.get("verbatim", ""))]):
                errors.append(f"{record_id} contains a secret pattern")
        elif record_type == "NTE":
            if record.get("evidence_id") not in records_by_id:
                errors.append(f"{record_id} missing evidence")
        elif record_type in {"NOTE", "IDEA"}:
            if not record.get("evidence_ids") or any(
                evidence_id not in records_by_id for evidence_id in record["evidence_ids"]
            ):
                errors.append(f"{record_id} missing evidence")
            if record.get("verification") != "UNVERIFIED" or record.get("adoption") != "NOT_ADOPTED":
                errors.append(f"{record_id} truth/adoption violation")
        elif record_type == "KID":
            if not record.get("evidence_ids") or any(
                evidence_id not in records_by_id for evidence_id in record["evidence_ids"]
            ):
                errors.append(f"{record_id} missing evidence")
            if record.get("note_id") not in records_by_id:
                errors.append(f"{record_id} missing note")
            if record.get("verification") != "UNVERIFIED" or record.get("adoption") != "NOT_ADOPTED":
                errors.append(f"{record_id} truth/adoption violation")
        elif record_type == "RGN":
            evidence = records_by_id.get(record.get("evidence_id"))
            if evidence is None or evidence.get("record_type") != "EV":
                errors.append(f"{record_id} missing evidence")
            if record.get("note_id") not in records_by_id:
                errors.append(f"{record_id} missing note")
            if record.get("card_id") not in records_by_id:
                errors.append(f"{record_id} missing card")
            if record.get("registry_type") not in REGISTRY_TYPES:
                errors.append(f"{record_id} invalid registry type")
            if record.get("normalized_term") != normalize_registry_term(
                str(record.get("term", ""))
            ):
                errors.append(f"{record_id} invalid normalized term")
            evidence_quote = str(record.get("evidence_quote", ""))
            if (
                evidence is not None
                and evidence_quote not in str(evidence.get("verbatim", ""))
            ):
                errors.append(f"{record_id} evidence quote is not literal")
            if record.get("evidence_quote_sha256") != sha256_text(evidence_quote):
                errors.append(f"{record_id} evidence quote hash mismatch")
            if record.get("nomination_mode") not in REGISTRY_NOMINATION_MODES:
                errors.append(f"{record_id} invalid nomination mode")
            if record.get("evidence_method") not in REGISTRY_EVIDENCE_METHODS:
                errors.append(f"{record_id} invalid evidence method")
            if (
                record.get("status") != "NEEDS_REVIEW"
                or record.get("verification") != "UNVERIFIED"
                or record.get("adoption") != "NOT_ADOPTED"
                or record.get("scope") != "CANDIDATE_ONLY"
                or record.get("external_ownership") != "UNVERIFIED"
                or record.get("not_a_product_commitment") is not True
            ):
                errors.append(f"{record_id} registry boundary violation")
        elif record_type == "LNK":
            if record.get("link_type") not in LINK_TYPES:
                errors.append(f"{record_id} invalid link type")
            for endpoint in ("from_id", "to_id"):
                value = record.get(endpoint)
                if not (value in records_by_id or str(value).startswith("projection:")):
                    errors.append(f"{record_id} invalid {endpoint}")
            if record.get("causal_claim") is not False:
                errors.append(f"{record_id} chronology/causation violation")
        elif record_type == "RTE":
            if record.get("card_id") not in records_by_id:
                errors.append(f"{record_id} missing card")
            if record.get("state") not in ROUTE_STATES:
                errors.append(f"{record_id} invalid route state")
            if HIDDEN_ID_RE.search(str(record.get("cue", ""))):
                errors.append(f"{record_id} cue contains hidden ID")
            try:
                parse_iso8601(str(record.get("original_event_time")), "original_event_time")
                parse_iso8601(str(record.get("transition_time")), "transition_time")
            except PilotError as exc:
                errors.append(f"{record_id} {exc}")
            if record.get("state") == "REACTIVATED":
                if record.get("reactivation_time") != record.get("transition_time"):
                    errors.append(f"{record_id} reactivation time mismatch")
                if record.get("reactivation_time") == record.get("original_event_time"):
                    errors.append(f"{record_id} original/reactivation times collapsed")
        elif record_type == "RCP":
            if record.get("transaction_sha256") != "PARENT_TRANSACTION_SHA256":
                errors.append(f"{record_id} invalid parent transaction locator")
    routes = latest_routes(view.records)
    for route in routes.values():
        if route.get("version", 1) > 1:
            prior = records_by_id.get(route.get("supersedes_id"))
            if prior is None:
                errors.append(f"{route['id']} missing superseded route")
            elif (prior.get("state"), route.get("state")) not in ROUTE_TRANSITIONS:
                errors.append(f"{route['id']} invalid route transition history")
            elif prior.get("original_event_time") != route.get("original_event_time"):
                errors.append(f"{route['id']} changed original event time")
    return errors


def validate_projection_files(store: Path, view: LedgerView) -> list[str]:
    errors: list[str] = []
    expected = build_projection_payloads(view)
    for name in PROJECTION_NAMES:
        path = store / name
        if not path.exists():
            errors.append(f"missing projection: {name}")
            continue
        actual = path.read_bytes()
        if actual != expected[name]:
            errors.append(f"projection mismatch: {name}")
    remembrance = expected["remembrance-string.txt"].decode("utf-8")
    if HIDDEN_ID_RE.search(remembrance):
        errors.append("remembrance string contains hidden record ID")
    current_routes = latest_routes(view.records)
    for route in current_routes.values():
        if route["state"] == "DORMANT" and route["cue"] in remembrance:
            errors.append(f"DORMANT route surfaced in remembrance string: {route['route_key']}")
    hot_start = json.loads(expected["hot-start.json"])
    if hot_start["estimated_tokens"] > hot_start["maximum_tokens"]:
        errors.append("hot-start total exceeds budget")
    for name, section in hot_start["sections"].items():
        if section["estimated_tokens"] > section["budget_tokens"]:
            errors.append(f"hot-start section exceeds budget: {name}")
        if name != "faint_old_leads":
            continue
        dormant_cues = {
            route["cue"] for route in current_routes.values() if route["state"] == "DORMANT"
        }
        rendered = canonical_json(section["content"])
        for cue in dormant_cues:
            if cue in rendered:
                errors.append(f"DORMANT cue surfaced in hot-start: {cue}")
    return errors


def self_test() -> dict[str, Any]:
    assert sha256_text("abc") == "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
    assert estimated_tokens("abcd") == 2
    assert contains_secret(["password: hunter2"])
    assert not contains_secret(["a harmless distinctive idea"])
    assert ("ACTIVE", "FADING") in ROUTE_TRANSITIONS
    assert ("ACTIVE", "DORMANT") not in ROUTE_TRANSITIONS
    assert normalize_registry_term("  Agent   Notetaking  ") == "agent notetaking"
    return {"status": "PASS", "module": "memory_core.py", **authority_fields()}


def main() -> int:
    parser = argparse.ArgumentParser(description="Self-test the Guth Take Notes deterministic core")
    parser.add_argument("--self-test", action="store_true", help="run deterministic module assertions")
    args = parser.parse_args()
    if not args.self_test:
        parser.error("--self-test is required when executing memory_core.py directly")
    print(json.dumps(self_test(), sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
