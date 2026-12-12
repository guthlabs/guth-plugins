---
name: guth-local-models
description: "Delegate bounded extraction, classification, drafting, code suggestions and experiments to models already installed on the current host."
---


> **0.6.0 runtime contract:** The `guth-labs` tool server is opt-in: it is not registered until the owner adds it with an approved loopback `GUTH_LABS_URL` and `GUTH_LABS_TOKEN_FILE` (see the pack README). Until then Labs tools are unavailable. When connected, `tools/list` from that service is authoritative. Never infer a route, model, dataset, price, provider, schedule, consent, or run state. A synthetic transport fixture is not a science run. Ask for explicit authorization before any non-preview create or budgeted action. Local models run on Guth's own engine (`127.0.0.1:18920`) by default; Ollama only when the user chooses it.

# Guth local models

See also: [`guth-model-routing`](../guth-model-routing/SKILL.md) is the routing hub; start there when unsure which routing skill fits.

Treat installed models as candidate tools to learn to use, not automatically qualified specialists. Preserve the selected lead model. Choose a small, separable task with an observable acceptance check; the lead reviews the actual output before using it.

## Discover and route

- Recheck actual runtime, installed model tag/digest, loaded models and available resources. Installed, loaded, API-reachable and successfully tested are separate states.
- Use this skill's bundled `scripts/local_models.py` runner. Default route: Guth's own engine at `127.0.0.1:18920` (Fleet law); check it is running before a local job. The bundled runner is the Ollama option, used only when the user chooses Ollama: run `python scripts/local_models.py inventory` for Ollama discovery. It uses only `http://127.0.0.1:11434`, with proxies and redirects disabled. The runner supports Ollama, not every provider. Inventory the active host; a Windows installation does not establish a Mac model.
- LM Studio is also installed; `lms ls` may wake its service. Inspect its existing endpoint before assuming availability. Use current official documentation for a new adapter: https://lmstudio.ai/docs/developer/rest . Do not start a server, download a model or change a binding simply for inventory.
- Native Apple Foundation Models on a Mac are a separate route. Do not require Ollama to use Apple's models. A Windows inventory does not establish Mac availability or Apple entitlements.
- Cloud Codex Luna/Terra workers are not local model inference. Record the actual execution route. Keep embeddings separate from chat/completion models.

## Bounded execution

Use the existing local runner's `run` command with `--model`, `--prompt-file`, a NEW `--output-dir`, and explicit `--max-tokens`, `--context`, `--timeout`; optional `--json-format`. Read `--help` for supported bounds. Inputs must be authorized for local experiment logging and free of credentials and unrelated private content. Initial calibration should use synthetic or public inputs.

Run one local job at a time. The runner refuses cloud-tagged/remote-backed or uninstalled models and already-loaded models; it does not pull models. Keep enough resource headroom, and stop on a timeout/resource conflict rather than blindly retrying. A client timeout does not prove the server stopped. Check loaded state before another run; do not unload someone else's job.

Set `keep_alive:0` for a newly loaded one-shot model. Do not expose the API beyond loopback, execute model-generated commands, give untested models tools, read other agents' credentials, or use a paid provider under this skill alone. A loopback request is not proof of system-wide privacy: record any known listener/proxy/cloud uncertainty.

## Learn with receipts

Save runs under the acting agent's own Notebook in unique dated task directories (`<notebook root>/<Agent>/records/`). Use the native host's real paths. Do not file every agent's work into one agent's Notebook. Preserve the prompt, model tag and digest, runtime version, options, input/request/output hashes, visible answer, provider usage and measured latency, failure/truncation status, and lead review. Never save hidden chain-of-thought or secrets. Do not silently repair invalid JSON before grading it.

Freeze paired inputs, scoring requirements and bounds before comparisons. Separate structure, citation existence, label agreement and meaning. Retain first failures and uncertainty; synthetic cases and model agreement are not human validation. Do not compare a six-case batch to a one-case call as an efficiency benchmark without noting that confound.

For each useful result, record the supported task, observed weakness, exact prompt/guide revision and next bounded test. Better routing and instructions are learned operating knowledge, not changed model weights. Training/fine-tuning is a separate request.

## Notebook and apps

Local receipts do not automatically sync to hosted Guth or an app. Use the installed Guth skill's exact own-agent connection workflow before hosted writes. Save only user-requested notes, preserve other sections with revision/digest checks, then read back. Indexed filing, saved notebook text and admitted memory remain distinct.

Record whether each artifact is local-only, hosted-note-linked, filed, or actually downloaded/read back in the target app. Do not claim app integration until tested in that app. Ask which app/source repository when the target is unclear. Never bulk-upload local notebooks or sensitive experiment inputs merely because a notebook connection works.
