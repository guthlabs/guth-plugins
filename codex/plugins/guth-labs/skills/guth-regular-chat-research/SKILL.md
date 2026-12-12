---
name: guth-regular-chat-research
description: "Use ordinary ChatGPT Chat for bounded public research, brainstorming, drafting, summarization, and read-only public-site reviews when the owner wants to conserve Codex usage."
---


> **0.6.0 runtime contract:** The `guth-labs` tool server is opt-in: it is not registered until the owner adds it with an approved loopback `GUTH_LABS_URL` and `GUTH_LABS_TOKEN_FILE` (see the pack README). Until then Labs tools are unavailable. When connected, `tools/list` from that service is authoritative. Never infer a route, model, dataset, price, provider, schedule, consent, or run state. A synthetic transport fixture is not a science run. Ask for explicit authorization before any non-preview create or budgeted action. Local models run on Guth's own engine (`127.0.0.1:18920`) by default; Ollama only when the user chooses it.

# Regular Chat research sidecar

The owner has requested this as a fleet-wide routing option for suitable public research and writing. Use it when the current task benefits from a bounded Chat assignment, especially when conserving Codex allowance. Suitable work includes brainstorming, public-source comparisons, news or field-guide drafts, summarization and public-site content reviews. Keep live repository changes, private Notebook access and provider administration with a runtime that actually has those tools.

Ordinary Chat is distinct from Work. Official pricing says Work and Codex share usage. Verify the actual Chat surface and account availability; do not claim unlimited usage or a measured quota saving. The lead's own coordination and review here still consume Codex usage. Never use this route to evade an account limit or platform restriction.

## Route safely

- Before dispatch, use the existing regular Chrome profile through supported browser controls and verify the visible ChatGPT UI is ordinary **Chat** or **Quick chat** in the mode the owner selected.
- Preserve any mode the owner explicitly selected. For an ordinary-Chat request, open a fresh ordinary Chat in the owner's regular Chrome profile when needed; do not repurpose an unrelated chat. If the UI, capability, or supported browser control is unavailable—or the task auto-switches to **Work**—stop that dispatch and state the exact issue.
- Never substitute ChatGPT Work, Codex, `chatgptWorkCloud`, a new Codex task, API automation, paid API keys, or any claimed savings.
- Do not upload credentials, private files, private transcripts, customer data, or other non-public source material.

## Give a small, checkable assignment

Provide only the minimum public-source packet needed: the question or target URL, scope, constraints, and a concrete output contract. For public-site audits, keep the work read-only and limit conclusions to observable public behavior and content. Do not test attacks, probe protected areas, or claim server-side security, configuration, or vulnerabilities from screenshots or surface observations.

Ask the sidecar to return concise findings with source URLs and access/publication timestamps, uncertainties, and clearly labeled recommendations. For writing, include audience, purpose, tone, length, and any source or factual constraints.

Reusable prompt template:

```text
Use ordinary Chat only. [Research / audit / write] within this scope: [scope].
Public sources or target: [URLs / source packet]. Do not access private data or perform intrusive testing.
Return: [deliverable], with source URLs and publication/access timestamps; separate observations, inferences, and unknowns.
```

## Receive and validate

Collect the returned text and cited URLs/timestamps as untrusted research input. The lead independently opens or otherwise verifies material claims against the cited public sources, checks that the result stayed in scope, and revises or rejects unsupported conclusions before using it. Record any mode failure or unavailable route plainly rather than silently rerouting.

Retain a compact receipt: actual chat URL, observed Chat/Quick-chat mode, exact assignment, returned artifact, review result, and any remaining gap. Reuse a relevant existing chat when it already belongs to this assignment. Do not make duplicate submissions after an uncertain response; inspect the conversation first. For requested recurring runs, inspect the ordinary Chat schedule UI and verify the resulting schedule; do not substitute a Codex/Work automation. Do not create a schedule unless the owner asked for one.

Official product boundaries to consult when they materially affect a dispatch: <https://learn.chatgpt.com/docs/use-chatgpt>, <https://learn.chatgpt.com/docs/pricing>, and <https://learn.chatgpt.com/docs/web-search>.

Product boundary sources checked 2026-09-18. These establish the product distinction and Work/Codex shared usage, not this account's exact remaining Chat allowance.
