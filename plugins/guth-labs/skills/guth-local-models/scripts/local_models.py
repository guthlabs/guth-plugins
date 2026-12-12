#!/usr/bin/env python3
"""Bounded, local-only Ollama experiment runner.  It never pulls models."""
import argparse
import hashlib
import json
import socket
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener

BASE_URL = "http://127.0.0.1:11434"
MAX_RESPONSE_BYTES = 4 * 1024 * 1024
MAX_PROMPT_BYTES = 128 * 1024


class LocalOnlyRedirects(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise RuntimeError("redirect refused")


class RunnerError(Exception):
    def __init__(self, code):
        self.code = code
        super().__init__(code)


def utc_now():
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def sha256_bytes(value):
    return hashlib.sha256(value).hexdigest()


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")


def bounded_json(data):
    try:
        return json.loads(data.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise RunnerError("invalid_json_response")


def request_json(path, payload=None, timeout=180):
    """Make one request to a literal loopback Ollama endpoint, without proxies."""
    if path not in ("/api/version", "/api/tags", "/api/ps", "/api/generate"):
        raise RunnerError("invalid_endpoint")
    body = None if payload is None else json.dumps(payload, separators=(",", ":")).encode("utf-8")
    request = Request(BASE_URL + path, data=body, method="GET" if body is None else "POST")
    if body is not None:
        request.add_header("Content-Type", "application/json")
    opener = build_opener(ProxyHandler({}), LocalOnlyRedirects())
    try:
        with opener.open(request, timeout=timeout) as response:
            data = response.read(MAX_RESPONSE_BYTES + 1)
    except TimeoutError:
        raise RunnerError("timeout_completion_unknown")
    except HTTPError:
        raise RunnerError("http_error_completion_unknown" if path == "/api/generate" else "http_error")
    except URLError:
        raise RunnerError("connection_error_completion_unknown" if path == "/api/generate" else "connection_error")
    except RuntimeError:
        raise RunnerError("redirect_refused")
    if len(data) > MAX_RESPONSE_BYTES:
        raise RunnerError("response_too_large")
    return bounded_json(data)


def inventory(timeout=180):
    result = {
        "captured_at": utc_now(),
        "version": request_json("/api/version", timeout=timeout),
        "tags": request_json("/api/tags", timeout=timeout),
        "ps": request_json("/api/ps", timeout=timeout),
    }
    validate_inventory(result)
    return result


def validate_inventory(value):
    if not isinstance(value, dict):
        raise RunnerError("inventory_invalid")
    if not isinstance(value.get("version"), dict) or not isinstance(value["version"].get("version"), str):
        raise RunnerError("inventory_invalid")
    for key in ("tags", "ps"):
        if not isinstance(value.get(key), dict) or not isinstance(value[key].get("models"), list):
            raise RunnerError("inventory_invalid")
        if not all(isinstance(item, dict) for item in value[key]["models"]):
            raise RunnerError("inventory_invalid")


def installed_model(inventory_data, name):
    validate_inventory(inventory_data)
    if ":cloud" in name.lower() or name.lower().endswith("-cloud"):
        raise RunnerError("cloud_model_refused")
    matches = [m for m in inventory_data.get("tags", {}).get("models", []) if m.get("name") == name]
    if len(matches) != 1 or not isinstance(matches[0].get("digest"), str) or not matches[0]["digest"]:
        raise RunnerError("model_not_installed_with_digest")
    model = matches[0]
    if contains_remote_model(model):
        raise RunnerError("remote_model_refused")
    details = model.get("details") if isinstance(model.get("details"), dict) else {}
    capabilities = model.get("capabilities", details.get("capabilities"))
    if capabilities is not None and "completion" not in capabilities:
        raise RunnerError("completion_unsupported")
    return model


def contains_remote_model(value):
    if isinstance(value, dict):
        return any((key in {"remote_model", "remote_host"} and bool(item)) or contains_remote_model(item) for key, item in value.items())
    if isinstance(value, list):
        return any(contains_remote_model(item) for item in value)
    return False


def read_prompt(path):
    try:
        with Path(path).open("rb") as file:
            raw = file.read(MAX_PROMPT_BYTES + 1)
    except OSError:
        raise RunnerError("prompt_file_unreadable")
    if len(raw) > MAX_PROMPT_BYTES:
        raise RunnerError("prompt_file_too_large")
    try:
        return raw, raw.decode("utf-8")
    except UnicodeDecodeError:
        raise RunnerError("prompt_file_not_utf8")


def redact_hidden(value):
    if isinstance(value, dict):
        return {k: redact_hidden(v) for k, v in value.items() if k.lower() not in {"thinking", "analysis", "reasoning"}}
    if isinstance(value, list):
        return [redact_hidden(item) for item in value]
    return value


def receipt_base(args):
    return {"schema_version": 1, "captured_at": utc_now(), "status": "failure", "data_classification": getattr(args, "data_classification", "unverified"), "data_classification_basis": "caller declaration, not an automatic privacy scan", "host": socket.gethostname(), "runtime": {"python": sys.version.split()[0], "ollama": None}, "model": {"tag": args.model, "digest": None}, "sha256": {"input": None, "request": None, "output": None}, "provider_usage": {}, "parameters": {"model": args.model, "max_tokens": args.max_tokens, "context": args.context, "socket_io_timeout_seconds": args.timeout, "seed": args.seed, "json_format": args.json_format}}


def create_output_dir(value):
    path = Path(value)
    try:
        path.mkdir(mode=0o700, parents=False, exist_ok=False)
    except OSError:
        raise RunnerError("output_dir_must_be_new")
    return path


def run(args):
    output_dir = create_output_dir(args.output_dir)
    receipt = receipt_base(args)
    started = time.monotonic()
    try:
        prompt_bytes, prompt = read_prompt(args.prompt_file)
        inv = inventory(args.timeout)
        validate_inventory(inv)
        write_json(output_dir / "inventory.json", inv)
        if inv["ps"]["models"]:
            raise RunnerError("models_already_loaded")
        model = installed_model(inv, args.model)
        payload = {"model": args.model, "prompt": prompt, "stream": False, "keep_alive": 0,
                   "options": {"temperature": 0, "seed": args.seed, "num_predict": args.max_tokens, "num_ctx": args.context}}
        if args.json_format:
            payload["format"] = "json"
        write_json(output_dir / "request.json", payload)
        receipt["sha256"]["input"] = sha256_bytes(prompt_bytes)
        receipt["sha256"]["request"] = sha256_bytes((output_dir / "request.json").read_bytes())
        receipt["model"] = {"tag": model["name"], "digest": model["digest"]}
        receipt["runtime"]["ollama"] = inv.get("version", {}).get("version")
        response = request_json("/api/generate", payload, args.timeout)
        sanitized = redact_hidden(response)
        write_json(output_dir / "raw_response.json", sanitized)
        if response.get("error") or response.get("done") is not True or not isinstance(response.get("response"), str):
            raise RunnerError("incomplete_or_missing_response")
        output_bytes = response["response"].encode("utf-8")
        (output_dir / "output.txt").write_bytes(output_bytes)
        receipt["sha256"]["output"] = sha256_bytes((output_dir / "output.txt").read_bytes())
        receipt["provider_usage"] = {key: response[key] for key in ("total_duration", "load_duration", "prompt_eval_count", "prompt_eval_cached_count", "prompt_eval_duration", "eval_count", "eval_duration", "done_reason") if key in response}
        if isinstance(response.get("model"), str):
            receipt["provider_returned_model"] = response["model"]
        receipt["truncated"] = response.get("done_reason") == "length"
        receipt["status"] = "truncated" if receipt["truncated"] else "success"
    except RunnerError as error:
        receipt["failure_code"] = error.code
    except Exception:
        receipt["failure_code"] = "internal_failure"
    receipt["walltime_seconds"] = round(time.monotonic() - started, 6)
    write_json(output_dir / "receipt.json", receipt)
    return 0 if receipt["status"] == "success" else 1


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    inventory_parser = commands.add_parser("inventory")
    inventory_parser.add_argument("--timeout", type=bounded_int(1, 300), default=180)
    run_parser = commands.add_parser("run")
    run_parser.add_argument("--model", required=True)
    run_parser.add_argument("--prompt-file", required=True)
    run_parser.add_argument("--output-dir", required=True)
    run_parser.add_argument("--max-tokens", type=bounded_int(1, 4096), default=1024)
    run_parser.add_argument("--context", type=bounded_int(1, 16384), default=8192)
    run_parser.add_argument("--timeout", type=bounded_int(1, 300), default=180)
    run_parser.add_argument("--seed", type=int, default=42)
    run_parser.add_argument("--json-format", action="store_true")
    run_parser.add_argument("--data-classification", choices=("synthetic", "public", "authorized-private", "unverified"), default="unverified")
    args = parser.parse_args(argv)
    if args.command == "inventory":
        try:
            print(json.dumps(inventory(args.timeout), indent=2, sort_keys=True))
            return 0
        except RunnerError as error:
            print(json.dumps({"status": "failure", "failure_code": error.code}), file=sys.stderr)
            return 1
    try:
        return run(args)
    except RunnerError as error:
        print(json.dumps({"status": "failure", "failure_code": error.code}), file=sys.stderr)
        return 1


def bounded_int(minimum, maximum):
    def parse(value):
        try:
            result = int(value)
        except ValueError:
            raise argparse.ArgumentTypeError("must be an integer")
        if not minimum <= result <= maximum:
            raise argparse.ArgumentTypeError("must be between %d and %d" % (minimum, maximum))
        return result
    return parse


if __name__ == "__main__":
    raise SystemExit(main())
