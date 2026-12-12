"""Attach evidenced execution context and verified local dataset paths to cards."""

from pathlib import Path
import hashlib
import json


def add_context(card, root):
    rid = card["run_id"]
    models = card["models"]
    env = dict(card.get("environment") or {})
    sources = []
    cloud = any("@cf/" in str(value) for value in models.values())
    if cloud and not models.get("device") and not models.get("base"):
        env.setdefault("execution_machine", "Cloudflare Workers AI")
    if rid == "guth-triage-refill-20261124-v1":
        env["execution_machine"] = "Cloudflare Workers AI"
        calls = root / "campaign/triage-refill/calls.jsonl"
        if calls.is_file():
            rows = [json.loads(line) for line in calls.read_bytes().splitlines() if line]
            for stage, key in (("teacher","teachers"),("judge","judges")):
                observed = sorted({r["model"] for r in rows if r.get("stage") == stage})
                if observed:
                    models[key] = observed
            sources.append(calls)
    if rid in ("macbook-curry-qwen1p7-20261124-v1","macbook-curry-1p7-template-ablation-v1"):
        roster = root / "evaluations/device-roster.json"
        if roster.is_file():
            observed = json.loads(roster.read_bytes())["macbook"]
            env.update(execution_machine="MacBook Air", chip=observed["hardware"], runtime=observed["runtime"])
            sources.append(roster)
        if rid == "macbook-curry-qwen1p7-20261124-v1":
            label_cost = card["cost"].get("upstream_accepted_targets_only",{})
            if label_cost:
                models["teacher"] = label_cost["teacher_model"]
                models["judge"] = label_cost["independent_judge_model"]
    if rid == "source-identified:imac-role-v2c-sequential-retry":
        meta = root / "training/pc-stream/role-v2c/IMAC_RUNTIME_POSTRUN.json"
        if meta.is_file():
            observed = json.loads(meta.read_bytes())
            env.update(execution_machine="iMac", runtime=f"MLX {observed['mlx']}")
            env["post_run_observation"] = observed
            sources.append(meta)
        hardware = meta.with_name("IMAC_HARDWARE_MODEL_RECEIPT.json")
        if hardware.is_file():
            item = json.loads(hardware.read_bytes())
            env.update(chip=item["chip"], memory=f"{item['unified_memory_gib']} GiB unified memory",
                       device_model=item["device_model_identifier"])
            models.update(base=item["base_model"], precision=item["precision"], revision=item["model_revision"])
            sources.append(hardware)
    for source in sources:
        rel = source.relative_to(root).as_posix()
        if not any(r.get("path") == rel for r in card["receipts"]):
            card["receipts"].append({"path":rel,"sha256":hashlib.sha256(source.read_bytes()).hexdigest()})
    if env:
        card["environment"] = env
    paths = {"curry-original-train":"training/pc-curry-v1/train.jsonl",
             "curry-generated-post-dev":"training/macbook-curry-1p7b/dev-panel/dev.jsonl",
             "guth-daily-triage-v1":"campaign/triage-refill/cases.json"}
    for data in card.get("dataset") or []:
        if isinstance(data,dict) and data.get("id") in paths:
            path = root / paths[data["id"]]
            if path.is_file() and hashlib.sha256(path.read_bytes()).hexdigest() == data.get("sha256"):
                data["path"] = path.relative_to(root).as_posix()
