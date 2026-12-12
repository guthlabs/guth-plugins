#!/usr/bin/env python3
"""Validate ledger integrity, record invariants, and exact projections."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from memory_core import (
    AUTHORITY,
    EFFECT_CEILING,
    SCHEMA_VERSION,
    PilotError,
    atomic_write,
    load_ledger,
    validate_projection_files,
    validate_records,
)


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate a Guth Take Notes draft store")
    parser.add_argument("--store", required=True, type=Path)
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    try:
        view = load_ledger(args.store)
        errors = []
        if not view.transactions:
            errors.append("ledger is empty")
        errors.extend(validate_records(view))
        errors.extend(validate_projection_files(args.store, view))
        report = {
            "status": "PASS" if not errors else "FAIL",
            "schema_version": SCHEMA_VERSION,
            "ledger_head_sha256": view.head_hash,
            "transaction_count": len(view.transactions),
            "record_count": len(view.records),
            "invariants_checked": 18,
            "errors": errors,
            "authority": AUTHORITY,
            "effect_ceiling": EFFECT_CEILING,
        }
    except PilotError as exc:
        report = {
            "status": "FAIL",
            "schema_version": SCHEMA_VERSION,
            "errors": [str(exc)],
            "authority": AUTHORITY,
            "effect_ceiling": EFFECT_CEILING,
        }
    rendered = (json.dumps(report, indent=2, sort_keys=True) + "\n").encode("utf-8")
    if args.report is not None:
        atomic_write(args.report, rendered)
    sys.stdout.buffer.write(rendered)
    return 0 if report["status"] == "PASS" else 2


if __name__ == "__main__":
    raise SystemExit(main())
