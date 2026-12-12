#!/usr/bin/env python3
"""Resolve a query through the bounded remembrance retrieval ladder."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any

from memory_core import (
    AUTHORITY,
    EFFECT_CEILING,
    PilotError,
    latest_routes,
    load_ledger,
)


TOKEN_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]*")
SENSITIVITY_RANK = {"PUBLIC": 0, "INTERNAL": 1, "RESTRICTED": 2}


def tokens(value: str) -> set[str]:
    return {token.casefold() for token in TOKEN_RE.findall(value)}


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Resolve one local query without authority or effects"
    )
    parser.add_argument("--store", required=True, type=Path)
    parser.add_argument("--query", required=True)
    parser.add_argument("--tenant-id", required=True)
    parser.add_argument("--namespace", required=True)
    parser.add_argument(
        "--max-sensitivity",
        choices=("PUBLIC", "INTERNAL", "RESTRICTED"),
        default="INTERNAL",
    )
    args = parser.parse_args()
    try:
        view = load_ledger(args.store)
        records = {record["id"]: record for record in view.records}
        cards = {
            record["id"]: record
            for record in view.records
            if record.get("record_type") == "KID"
        }
        notes = {
            record["id"]: record
            for record in view.records
            if record.get("record_type") in {"NOTE", "IDEA"}
        }
        evidence = {
            record["id"]: record
            for record in view.records
            if record.get("record_type") == "EV"
        }
        links = [
            record
            for record in view.records
            if record.get("record_type") == "LNK"
        ]
        routes = latest_routes(view.records)
        receipts_by_record: dict[str, list[str]] = {}
        for transaction in view.transactions:
            receipt_ids = [
                record["id"]
                for record in transaction["records"]
                if record.get("record_type") == "RCP"
            ]
            for record in transaction["records"]:
                receipts_by_record.setdefault(record["id"], []).extend(receipt_ids)

        def cards_for_id(record_id: str) -> set[str]:
            result: set[str] = set()
            if record_id in cards:
                result.add(record_id)
            if record_id in notes:
                result.update(
                    card_id
                    for card_id, card in cards.items()
                    if card["note_id"] == record_id
                )
            if record_id in evidence:
                result.update(
                    card_id
                    for card_id, card in cards.items()
                    if record_id in card["evidence_ids"]
                )
            for route in routes.values():
                if record_id in {route["id"], route["route_key"]}:
                    result.add(route["card_id"])
            receipt = records.get(record_id)
            if receipt and receipt.get("record_type") == "RCP":
                for appended_id in receipt.get("appended_record_ids", []):
                    result.update(cards_for_id(appended_id))
            return result

        query_folded = args.query.strip().casefold()
        query_tokens = tokens(args.query)
        scored: dict[str, tuple[int, str]] = {}

        def nominate(card_id: str, score: int, basis: str) -> None:
            if card_id not in cards:
                return
            current = scored.get(card_id)
            candidate = (score, basis)
            if current is None or candidate[0] > current[0]:
                scored[card_id] = candidate

        # 1. Stable ID and literal cue.
        for record_id in records:
            if query_folded == record_id.casefold():
                for card_id in cards_for_id(record_id):
                    nominate(card_id, 120, "STABLE_ID")
        for route in routes.values():
            if query_folded in {
                route["cue"].casefold(),
                route["route_key"].casefold(),
                route["id"].casefold(),
            }:
                nominate(route["card_id"], 115, "LITERAL_CUE")

        # 2. Human note or card.
        for card_id, card in cards.items():
            note = notes.get(card["note_id"])
            if query_folded == card["statement"].casefold():
                nominate(card_id, 110, "EXACT_CARD")
            if note is not None and query_folded == note["text"].casefold():
                nominate(card_id, 108, "EXACT_NOTE")

        # 3 and 4. Projection context and lexical discovery of routes/notes/cards.
        for route in routes.values():
            card = cards.get(route["card_id"])
            if card is None:
                continue
            note = notes.get(card["note_id"], {})
            candidate_tokens = (
                tokens(route["cue"])
                | tokens(card["statement"])
                | tokens(str(note.get("text", "")))
            )
            overlap = len(query_tokens & candidate_tokens)
            if overlap:
                nominate(card["id"], overlap, "LEXICAL_CANDIDATE")
            target = card.get("projection_target", "NONE")
            if target in {"CALENDAR", "BACKLOG"} and target.casefold() in query_tokens:
                nominate(card["id"], max(2, overlap + 1), "PROJECTION_CONTEXT")

        # Typed one-hop links nominate a lower-ranked neighbor without erasing chronology.
        primary_ids = set(scored)
        for link in links:
            endpoint_cards = cards_for_id(link["from_id"]) | cards_for_id(link["to_id"])
            if primary_ids & endpoint_cards:
                for card_id in endpoint_cards - primary_ids:
                    nominate(card_id, 0, f"ONE_HOP_{link['link_type']}")

        ordered = sorted(
            (
                (score, card_id, basis)
                for card_id, (score, basis) in scored.items()
                if score > 0
            ),
            key=lambda item: (-item[0], item[1]),
        )
        if not ordered:
            result: dict[str, Any] = {"status": "NOT_FOUND", "candidates": []}
        else:
            top_score = ordered[0][0]
            top = [candidate for candidate in ordered if candidate[0] == top_score]
            eligible: list[tuple[int, str, str]] = []
            withheld: list[dict[str, str]] = []
            for candidate in top:
                card = cards[candidate[1]]
                reason = None
                if card["tenant_id"] != args.tenant_id:
                    reason = "TENANT"
                elif card["namespace"] != args.namespace:
                    reason = "NAMESPACE"
                elif SENSITIVITY_RANK[card["sensitivity"]] > SENSITIVITY_RANK[
                    args.max_sensitivity
                ]:
                    reason = "SENSITIVITY"
                elif card["source_eligibility"] != "ELIGIBLE":
                    reason = "SOURCE_ELIGIBILITY"
                elif card["adoption"] == "WITHDRAWN":
                    reason = "WITHDRAWN"
                elif card["verification"] == "WITHHELD":
                    reason = "VERIFICATION"
                elif any(
                    evidence[evidence_id]["source_eligibility"] != "ELIGIBLE"
                    for evidence_id in card["evidence_ids"]
                ):
                    reason = "EVIDENCE_ELIGIBILITY"
                if reason is None:
                    eligible.append(candidate)
                else:
                    withheld.append({"card_id": card["id"], "reason": reason})
            unique_cards = {candidate[1]: candidate for candidate in eligible}
            if not unique_cards and withheld:
                result = {"status": "WITHHELD", "candidates": withheld}
            elif len(unique_cards) != 1:
                result = {
                    "status": "AMBIGUOUS",
                    "candidates": sorted(unique_cards),
                }
            else:
                score, card_id, basis = next(iter(unique_cards.values()))
                card = cards[card_id]
                exact_evidence = []
                receipt_ids: set[str] = set(receipts_by_record.get(card_id, []))
                for evidence_id in card["evidence_ids"]:
                    envelope = evidence[evidence_id]
                    receipt_ids.update(receipts_by_record.get(evidence_id, []))
                    exact_evidence.append(
                        {
                            "evidence_id": evidence_id,
                            "source_id": envelope["source_id"],
                            "version": envelope["version"],
                            "sha256": envelope["sha256"],
                            "locator": envelope["locator"],
                            "span": envelope["span"],
                            "event_time": envelope["event_time"],
                            "observed_time": envelope["observed_time"],
                            "verbatim_sha256": envelope["verbatim_sha256"],
                        }
                    )
                associations = []
                for link in links:
                    if card_id not in cards_for_id(link["from_id"]) | cards_for_id(
                        link["to_id"]
                    ):
                        continue
                    other = (
                        link["to_id"] if link["from_id"] == card_id else link["from_id"]
                    )
                    associated_cards = sorted(cards_for_id(other) - {card_id})
                    associations.append(
                        {
                            "link_id": link["id"],
                            "link_type": link["link_type"],
                            "other_endpoint": other,
                            "associated_card_ids": associated_cards,
                            "causal_claim": False,
                        }
                    )
                result = {
                    "status": "RESOLVED",
                    "match_basis": basis,
                    "match_score": score,
                    "card": {
                        "id": card["id"],
                        "statement": card["statement"],
                        "verification": card["verification"],
                        "adoption": card["adoption"],
                        "contradiction": card["contradiction"],
                        "projection_target": card["projection_target"],
                    },
                    "typed_one_hop_associations": associations,
                    "exact_evidence": exact_evidence,
                    "receipt_ids": sorted(receipt_ids),
                }
        result.update({"authority": AUTHORITY, "effect_ceiling": EFFECT_CEILING})
        print(json.dumps(result, indent=2, sort_keys=True))
        return 0
    except PilotError as exc:
        print(
            json.dumps(
                {
                    "status": "NOT_FOUND",
                    "error": str(exc),
                    "authority": AUTHORITY,
                    "effect_ceiling": EFFECT_CEILING,
                },
                sort_keys=True,
            )
        )
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
