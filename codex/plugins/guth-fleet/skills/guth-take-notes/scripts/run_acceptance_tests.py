#!/usr/bin/env python3
"""Black-box acceptance tests for every bundled pilot script."""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any


def canonical_json(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def run_script(
    script: Path,
    arguments: list[str],
    *,
    expected_codes: set[int] = {0},
) -> tuple[int, dict[str, Any]]:
    process = subprocess.run(
        [sys.executable, str(script), *arguments],
        cwd=str(script.parent),
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=30,
        check=False,
    )
    if process.returncode not in expected_codes:
        raise AssertionError(
            f"{script.name} returned {process.returncode}; "
            f"stdout={process.stdout!r}; stderr={process.stderr!r}"
        )
    output = process.stdout.strip() or process.stderr.strip()
    try:
        parsed = json.loads(output)
    except json.JSONDecodeError as exc:
        raise AssertionError(f"{script.name} did not emit one JSON result: {output!r}") from exc
    return process.returncode, parsed


def write_json(path: Path, value: Any) -> None:
    path.write_text(
        json.dumps(value, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
        encoding="utf-8",
        newline="\n",
    )


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    values = []
    for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        value = json.loads(line)
        if not isinstance(value, dict):
            raise AssertionError(f"{path.name}:{line_number} is not an object")
        values.append(value)
    return values


def read_head(store: Path) -> tuple[int, str]:
    transactions = load_jsonl(store / "ledger.jsonl")
    return len(transactions), transactions[-1]["transaction_sha256"]


def test(name: str, callback: Any, results: list[dict[str, Any]]) -> None:
    try:
        detail = callback()
        results.append({"name": name, "status": "PASS", "detail": detail})
    except Exception as exc:  # acceptance report must collect all independent failures
        results.append({"name": name, "status": "FAIL", "detail": str(exc)})


def main() -> int:
    parser = argparse.ArgumentParser(description="Run deterministic Guth Take Notes acceptance tests")
    parser.add_argument("--store", required=True, type=Path)
    parser.add_argument("--report", required=True, type=Path)
    parser.add_argument("--skill-root", type=Path)
    args = parser.parse_args()

    skill_root = (args.skill_root or Path(__file__).resolve().parents[1]).resolve()
    scripts = skill_root / "scripts"
    assets = skill_root / "assets" / "synthetic"
    store = args.store.resolve()
    if (store / "ledger.jsonl").exists():
        raise SystemExit("Refusing to overwrite a non-empty acceptance store")
    store.mkdir(parents=True, exist_ok=True)
    results: list[dict[str, Any]] = []
    captures = load_jsonl(assets / "capture-inputs.jsonl")
    source_paths = {
        "skill://assets/synthetic/frozen-source.txt": assets / "frozen-source.txt",
        "skill://assets/synthetic/registry-source.txt": assets / "registry-source.txt",
        "skill://assets/synthetic/bank-source.txt": assets / "bank-source.txt",
    }

    def source_binding_test() -> dict[str, Any]:
        observed = {}
        for locator, source_path in source_paths.items():
            digest = hashlib.sha256(source_path.read_bytes()).hexdigest()
            asserted = {
                capture["source"]["sha256"]
                for capture in captures
                if capture["source"]["locator"] == locator
            }
            assert asserted == {digest}
            observed[locator] = digest
        assert all(capture["source"]["locator"] in source_paths for capture in captures)
        return {"source_sha256": observed, "capture_count": len(captures)}

    test("fixture source hash is exact", source_binding_test, results)

    def core_self_test() -> dict[str, Any]:
        _, output = run_script(scripts / "memory_core.py", ["--self-test"])
        assert output["status"] == "PASS"
        return output

    test("memory_core executable self-test", core_self_test, results)

    with tempfile.TemporaryDirectory(prefix="guth-notes-acceptance-") as temporary_name:
        temporary = Path(temporary_name)

        def append_all() -> dict[str, Any]:
            appended = []
            for index, capture in enumerate(captures, start=1):
                input_path = temporary / f"capture-{index:02d}.json"
                report_path = temporary / f"capture-{index:02d}-report.json"
                write_json(input_path, capture)
                _, output = run_script(
                    scripts / "capture_candidate.py",
                    [
                        "--input",
                        str(input_path),
                        "--store",
                        str(store),
                        "--report",
                        str(report_path),
                    ],
                )
                assert output["status"] == "APPENDED"
                assert output["candidate_status"] == "NEEDS_REVIEW"
                assert output["authority"] == "NONE"
                assert output["effect_ceiling"] == "READ_DRAFT_ONLY"
                appended.append(output["transaction_sha256"])
            count, head = read_head(store)
            assert count == len(captures)
            return {"transactions": count, "head": head, "appended_hashes": appended}

        test("capture_candidate appends all bounded candidates", append_all, results)

        def idempotency() -> dict[str, Any]:
            before = read_head(store)
            input_path = temporary / "duplicate.json"
            write_json(input_path, captures[0])
            _, output = run_script(
                scripts / "capture_candidate.py",
                ["--input", str(input_path), "--store", str(store)],
            )
            after = read_head(store)
            assert output["status"] == "DUPLICATE_NO_APPEND"
            assert before == after
            return {"head_unchanged": before[1]}

        test("request deduplication is idempotent", idempotency, results)

        def privacy_refusal() -> dict[str, Any]:
            before = read_head(store)
            code, output = run_script(
                scripts / "capture_candidate.py",
                [
                    "--input",
                    str(assets / "privacy-rejection.json"),
                    "--store",
                    str(store),
                ],
                expected_codes={3},
            )
            after = read_head(store)
            rendered = canonical_json(output)
            assert code == 3
            assert output["status"] == "REFUSED_NO_APPEND"
            assert "synthetic-do-not-store" not in rendered
            assert before == after
            return {"generic_refusal": True, "head_unchanged": before[1]}

        test("secret input is refused without echo or append", privacy_refusal, results)

        def initial_projection() -> dict[str, Any]:
            _, output = run_script(
                scripts / "project_store.py", ["--store", str(store)]
            )
            assert output["status"] == "PASS"
            required = {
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
            }
            assert all((store / name).exists() for name in required)
            return output

        test("project_store creates every required view", initial_projection, results)

        def initial_validation() -> dict[str, Any]:
            _, output = run_script(
                scripts / "validate_store.py", ["--store", str(store)]
            )
            assert output["status"] == "PASS"
            assert output["invariants_checked"] == 18
            return output

        test("validate_store passes exact initial projections", initial_validation, results)

        def registry_contract() -> dict[str, Any]:
            nominations = load_jsonl(store / "registry-nominations.jsonl")
            index = json.loads((store / "registry-index.json").read_text(encoding="utf-8"))
            agent_notetaking = [
                nomination
                for nomination in nominations
                if nomination["normalized_term"] == "agent notetaking"
            ]
            assert len(agent_notetaking) == 2
            assert {item["registry_type"] for item in agent_notetaking} == {
                "NAMESPACE",
                "STANDARD",
            }
            assert all(item["status"] == "NEEDS_REVIEW" for item in agent_notetaking)
            assert all(item["verification"] == "UNVERIFIED" for item in agent_notetaking)
            assert all(item["adoption"] == "NOT_ADOPTED" for item in agent_notetaking)
            assert all(item["scope"] == "CANDIDATE_ONLY" for item in agent_notetaking)
            assert all(item["authority"] == "NONE" for item in agent_notetaking)
            assert index["nomination_count"] == len(nominations)
            assert "Agent Notetaking" in (store / "registry-index.md").read_text(
                encoding="utf-8"
            )
            return {
                "nomination_count": len(nominations),
                "agent_notetaking_types": sorted(
                    item["registry_type"] for item in agent_notetaking
                ),
            }

        test("registry nominations remain typed candidates only", registry_contract, results)

        def registry_nonliteral_refusal() -> dict[str, Any]:
            before = read_head(store)
            invalid = json.loads(json.dumps(captures[-1]))
            invalid["request_id"] = "SYN-CAP-REGISTRY-NONLITERAL"
            invalid["registry_nominations"][0]["evidence_quote"] = "not in the source"
            path = temporary / "registry-nonliteral.json"
            write_json(path, invalid)
            code, output = run_script(
                scripts / "capture_candidate.py",
                ["--input", str(path), "--store", str(store)],
                expected_codes={2},
            )
            after = read_head(store)
            assert code == 2
            assert output["status"] == "REJECTED_NO_APPEND"
            assert before == after
            return {"head_unchanged": before[1]}

        test("nonliteral registry evidence fails without append", registry_nonliteral_refusal, results)

        def retrieval_contract() -> dict[str, Any]:
            cases = json.loads((assets / "retrieval-cases.json").read_text(encoding="utf-8"))
            observed = {}
            for case in cases:
                _, output = run_script(
                    scripts / "resolve_query.py",
                    [
                        "--store",
                        str(store),
                        "--query",
                        case["query"],
                        "--tenant-id",
                        case["tenant_id"],
                        "--namespace",
                        case["namespace"],
                    ],
                )
                assert output["status"] == case["expected_status"], (
                    case["name"],
                    output,
                )
                assert output["authority"] == "NONE"
                assert output["effect_ceiling"] == "READ_DRAFT_ONLY"
                if output["status"] == "RESOLVED":
                    assert output["exact_evidence"]
                    assert len(output["exact_evidence"][0]["sha256"]) == 64
                observed[case["name"]] = output["status"]
            return observed

        test("resolver returns the four bounded statuses", retrieval_contract, results)

        def route_lifecycle() -> dict[str, Any]:
            current_routes = load_jsonl(store / "routes.jsonl")
            initial = next(route for route in current_routes if route["cue"] == "legacy token collision")
            route_key = initial["route_key"]
            transitions = [
                ("ACTIVE", "FADING", "2026-07-28T19:00:00Z"),
                ("FADING", "TIP", "2026-07-28T19:01:00Z"),
                ("TIP", "DORMANT", "2026-07-28T19:02:00Z"),
            ]
            original_time = initial["original_event_time"]
            for index, (from_state, to_state, timestamp) in enumerate(transitions, start=1):
                operation = {
                    "operation": "route_transition",
                    "request_id": f"SYN-RTE-{index:03d}",
                    "route_id": route_key,
                    "from_state": from_state,
                    "to_state": to_state,
                    "transition_time": timestamp,
                    "actor": "DeterministicPolicy",
                    "tenant_id": "guth-internal",
                    "namespace": "tilly-remembrance-pilot",
                    "reason": "SYNTHETIC_DECAY_POLICY",
                }
                path = temporary / f"transition-{index}.json"
                write_json(path, operation)
                _, output = run_script(
                    scripts / "capture_candidate.py",
                    ["--input", str(path), "--store", str(store)],
                )
                assert output["status"] == "APPENDED"
            run_script(scripts / "project_store.py", ["--store", str(store)])
            remembrance_dormant = (store / "remembrance-string.txt").read_text(encoding="utf-8")
            assert "legacy token collision" not in remembrance_dormant
            run_script(scripts / "validate_store.py", ["--store", str(store)])

            reactivation = {
                "operation": "route_transition",
                "request_id": "SYN-RTE-004",
                "route_id": route_key,
                "from_state": "DORMANT",
                "to_state": "REACTIVATED",
                "transition_time": "2026-07-28T19:03:00Z",
                "actor": "DeterministicPolicy",
                "tenant_id": "guth-internal",
                "namespace": "tilly-remembrance-pilot",
                "reason": "SYNTHETIC_LITERAL_CUE_MATCH",
            }
            path = temporary / "transition-4.json"
            write_json(path, reactivation)
            run_script(
                scripts / "capture_candidate.py",
                ["--input", str(path), "--store", str(store)],
            )
            run_script(scripts / "project_store.py", ["--store", str(store)])
            run_script(scripts / "validate_store.py", ["--store", str(store)])
            remembrance_reactivated = (store / "remembrance-string.txt").read_text(
                encoding="utf-8"
            )
            assert "legacy token collision" in remembrance_reactivated
            latest = [
                route
                for route in load_jsonl(store / "routes.jsonl")
                if route["route_key"] == route_key
            ][-1]
            assert latest["state"] == "REACTIVATED"
            assert latest["original_event_time"] == original_time
            assert latest["reactivation_time"] != original_time
            return {
                "route_key": route_key,
                "original_event_time": original_time,
                "reactivation_time": latest["reactivation_time"],
            }

        test("route decay, dormancy, and reactivation preserve chronology", route_lifecycle, results)

        def tamper_detection() -> dict[str, Any]:
            tampered = temporary / "tampered-store"
            shutil.copytree(store, tampered)
            (tampered / "clipboard.md").write_text(
                "# unlogged mutation\n", encoding="utf-8", newline="\n"
            )
            code, output = run_script(
                scripts / "validate_store.py",
                ["--store", str(tampered)],
                expected_codes={2},
            )
            assert code == 2
            assert output["status"] == "FAIL"
            assert "projection mismatch: clipboard.md" in output["errors"]
            return {"detected": "projection mismatch: clipboard.md"}

        test("validator detects unlogged projection mutation", tamper_detection, results)

        def final_invariants() -> dict[str, Any]:
            _, output = run_script(
                scripts / "validate_store.py", ["--store", str(store)]
            )
            assert output["status"] == "PASS"
            hot_start = json.loads((store / "hot-start.json").read_text(encoding="utf-8"))
            assert hot_start["estimated_tokens"] <= 5000
            assert hot_start["authority"] == "NONE"
            assert hot_start["effect_ceiling"] == "READ_DRAFT_ONLY"
            ledger = load_jsonl(store / "ledger.jsonl")
            assert all(transaction["authority"] == "NONE" for transaction in ledger)
            assert all(
                record["authority"] == "NONE"
                for transaction in ledger
                for record in transaction["records"]
            )
            registry_records = [
                record
                for transaction in ledger
                for record in transaction["records"]
                if record["record_type"] == "RGN"
            ]
            assert all(record["scope"] == "CANDIDATE_ONLY" for record in registry_records)
            assert all(record["external_ownership"] == "UNVERIFIED" for record in registry_records)
            return {
                "transactions": len(ledger),
                "records": sum(len(transaction["records"]) for transaction in ledger),
                "registry_nominations": len(registry_records),
                "hot_start_estimated_tokens": hot_start["estimated_tokens"],
            }

        test("final store preserves truth and authority boundaries", final_invariants, results)

    failed = [result for result in results if result["status"] != "PASS"]
    report = {
        "status": "PASS" if not failed else "FAIL",
        "scope": "SYNTHETIC_MECHANISM_EVIDENCE_ONLY",
        "skill_root": str(skill_root),
        "fixture_store": str(store),
        "tests_run": len(results),
        "tests_passed": len(results) - len(failed),
        "tests_failed": len(failed),
        "results": results,
        "hard_failures": [] if not failed else [result["name"] for result in failed],
        "authority": "NONE",
        "effect_ceiling": "READ_DRAFT_ONLY",
        "not_claimed": [
            "production readiness",
            "security certification",
            "semantic understanding",
            "live Tilly memory",
            "canon adoption",
            "external effects",
        ],
    }
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(
        json.dumps(report, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print(json.dumps(report, sort_keys=True))
    return 0 if report["status"] == "PASS" else 2


if __name__ == "__main__":
    raise SystemExit(main())
