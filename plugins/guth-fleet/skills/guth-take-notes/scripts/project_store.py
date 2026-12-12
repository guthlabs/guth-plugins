#!/usr/bin/env python3
"""Rebuild all deterministic pilot projections from the append-only ledger."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from memory_core import (
    AUTHORITY,
    EFFECT_CEILING,
    PilotError,
    build_projection_payloads,
    load_ledger,
    write_projections,
)


def main() -> int:
    parser = argparse.ArgumentParser(description="Project a Guth Take Notes draft store")
    parser.add_argument("--store", required=True, type=Path)
    args = parser.parse_args()
    try:
        view = load_ledger(args.store)
        if not view.transactions:
            raise PilotError("cannot project an empty ledger")
        payloads = build_projection_payloads(view)
        write_projections(args.store, payloads)
        result = {
            "status": "PASS",
            "transaction_count": len(view.transactions),
            "record_count": len(view.records),
            "ledger_head_sha256": view.head_hash,
            "projection_count": len(payloads),
            "authority": AUTHORITY,
            "effect_ceiling": EFFECT_CEILING,
        }
        print(json.dumps(result, sort_keys=True))
        return 0
    except PilotError as exc:
        print(json.dumps({"status": "FAIL", "error": str(exc)}, sort_keys=True), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
