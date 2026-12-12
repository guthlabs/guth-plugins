#!/usr/bin/env python3
"""Append one deterministic capture or route-transition transaction."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from memory_core import (
    AUTHORITY,
    EFFECT_CEILING,
    ExclusiveLedgerLock,
    PilotError,
    PrivateInputError,
    append_transaction,
    atomic_write,
    load_ledger,
    prepare_capture_transaction,
    prepare_route_transition,
)


def load_input(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise PilotError("input file is not readable valid JSON") from exc
    if not isinstance(value, dict):
        raise PilotError("input must be one JSON object")
    return value


def receipt_ids(transaction: dict[str, Any]) -> list[str]:
    return [
        record["id"]
        for record in transaction["records"]
        if record.get("record_type") == "RCP"
    ]


def safe_report(
    status: str,
    *,
    transaction: dict[str, Any] | None = None,
    error: str | None = None,
) -> dict[str, Any]:
    report: dict[str, Any] = {
        "status": status,
        "authority": AUTHORITY,
        "effect_ceiling": EFFECT_CEILING,
    }
    if transaction is not None:
        report.update(
            {
                "request_id": transaction["request_id"],
                "transaction_sequence": transaction["sequence"],
                "transaction_sha256": transaction["transaction_sha256"],
                "record_ids": [record["id"] for record in transaction["records"]],
                "receipt_ids": receipt_ids(transaction),
                "candidate_status": "NEEDS_REVIEW",
            }
        )
    if error is not None:
        report["error"] = error
    return report


def write_report(path: Path | None, report: dict[str, Any]) -> None:
    rendered = (json.dumps(report, indent=2, sort_keys=True) + "\n").encode("utf-8")
    if path is not None:
        atomic_write(path, rendered)
    sys.stdout.buffer.write(rendered)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Append an authority-null Guth note candidate or route transition"
    )
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--store", required=True, type=Path)
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    try:
        raw = load_input(args.input)
        with ExclusiveLedgerLock(args.store):
            view = load_ledger(args.store)
            if raw.get("operation") == "capture":
                from memory_core import validate_capture_input

                normalized = validate_capture_input(raw)
                disposition, prior, unsigned = prepare_capture_transaction(normalized, view)
            elif raw.get("operation") == "route_transition":
                disposition, prior, unsigned = prepare_route_transition(raw, view)
            else:
                raise PilotError("operation must be capture or route_transition")
            if disposition == "DUPLICATE":
                assert prior is not None
                write_report(args.report, safe_report("DUPLICATE_NO_APPEND", transaction=prior))
                return 0
            assert unsigned is not None
            transaction = append_transaction(args.store, unsigned)
        write_report(args.report, safe_report("APPENDED", transaction=transaction))
        return 0
    except PrivateInputError:
        write_report(
            args.report,
            safe_report("REFUSED_NO_APPEND", error="capture refused by privacy policy"),
        )
        return 3
    except PilotError as exc:
        write_report(args.report, safe_report("REJECTED_NO_APPEND", error=str(exc)))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
