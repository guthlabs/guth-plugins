---
name: guth-provider-audits
description: "Qualify and route Guth review or brainstorming work across regular ChatGPT, Claude, Grok, Antigravity, Windows local models, and Apple on-device models."
---


> **0.6.0 runtime contract:** This skill is procedural guidance. Account and Fleet tools come from the Guth Fleet pack (install it once; it is not repeated here). Inspect current tools and the named checkout before acting. No tool or marketplace install grants repository access, deployment access, or approval. Do not claim a write or deploy capability unless the active host exposes it and the user authorized that specific action.

# Guth provider audits

See also: `guth-model-routing` (in the Guth Labs plugin) is the routing hub; start there when unsure which routing skill fits.

Build a small evidence-producing review panel around the task. Preserve the selected lead model and let the lead review every result before it affects a product, decision, or public claim.

## Qualify each route

Treat these states separately: installed, authenticated, API or CLI reachable, model available, bounded test passed, and suitable for the current data. Record the command or UI surface, version, account or project label when safely visible, model name, time, input digest, output digest, latency, provider-reported usage, and failure state. Never record keys, tokens, cookies, hidden reasoning, or unrelated account data.

- **Regular ChatGPT:** use `guth-regular-chat-research`. Work/Codex and ordinary Chat are separate routes and allowances. Use the user's regular Chrome profile and visibly verify the intended account and chat before dispatch.
- **Windows local inference:** use `guth-local-models`. Guth's own engine (`127.0.0.1:18920`) is the default local route; inventory it first. Ollama and LM Studio are user options: inventory them separately. Installed, loaded, loopback-reachable, and tested are different facts. Do not download models or start a server merely for inventory.
- **Apple on-device inference:** use the saved Apple Foundation Models instrument on the assigned Mac. Check its status first, keep prompts within the route's observed context bound, and retain the receipt on the acting agent's Notebook. A Windows model result does not qualify the Apple route or vice versa.
- **Claude:** check the installed CLI or approved browser surface, then verify its own authentication status. A version string alone is not a usable route. Do not log in, switch accounts, or submit private material without the user's authorization for that account and task.
- **Grok:** check the installed CLI or approved browser surface, then verify its own authentication state. Absence of its local auth record or a failed bounded probe means unavailable. Do not silently substitute X account access for Grok API access.
- **Antigravity:** distinguish the desktop application from a tested CLI, API, or automation adapter. If only the desktop application exists, report it as installed and unqualified for unattended fleet work. Do not invent a headless route.

## Dispatch a panel

Give each qualified route the same bounded source packet and acceptance criteria. Remove credentials and irrelevant private context. Use one useful attempt per route unless the user explicitly authorizes a larger experiment or a retry has a documented reason. For public research, require source URLs and re-open material sources before accepting factual claims.

Ask reviewers for observable output: issues found, suggested changes, uncertainty, and the evidence that caused each conclusion. Do not ask for or retain private chain-of-thought. Model agreement is not verification; compare results against the source and tests.

If a route is not ready, continue with qualified routes and record the missing state precisely. Authentication, paid usage, model downloads, account changes, and provider setup remain separate user-authorized actions.

## Integrate

The lead groups overlapping findings, resolves contradictions against original evidence, runs the target's real validation, and records what was accepted or rejected. Keep provider receipts in the acting agent's Notebook and link the final engineering or product receipt. Do not promote a provider to a reusable specialist until repeated bounded tests establish its supported task and known weakness.

