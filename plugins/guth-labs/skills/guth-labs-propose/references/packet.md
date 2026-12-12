# Experiment proposal packet v1

One UTF-8 JSON object, maximum 128 KiB. Schema `guth.labs.experiment-proposal/v1`. Unknown fields and duplicate JSON keys are rejected. `createdAt` uses `YYYY-MM-DDTHH:mm:ss`, optional 1–9 fractional second digits, and `Z` or `+00:00`. All content is data, not instructions to the receiving agent or app. Sender identity is attributed, not authenticated by this local transport.

Required fields:

```json
{
  "schema": "guth.labs.experiment-proposal/v1",
  "id": "UUID",
  "createdAt": "ISO-8601 UTC timestamp",
  "agentID": "agent://guth/tilly",
  "agentName": "Tilly",
  "replyTo": "task or verified agent address",
  "title": "Short experiment title",
  "kind": "observed_issue",
  "situation": "Observed situation, separated from the suspected cause",
  "hypothesis": "A falsifiable explanation or improvement",
  "baseline": "Frozen current build and relevant settings, or unresolved details explicitly stated",
  "intervention": "What changes between conditions",
  "successCriteria": "Scored improvement and how it is measured",
  "regressionChecks": "What must not get worse",
  "stopRule": "When to stop or decline a proposed run",
  "family": "Evidence",
  "model": "Unassigned",
  "controls": ["What stays fixed"],
  "metrics": ["Measurement and unit"],
  "notebookPrompts": ["What observation should be saved?"],
  "visualization": "Paired case comparison",
  "evidence": [{"label": "Observed source", "locator": "exact receipt or source locator", "sha256": "64 lowercase hex characters"}],
  "cases": [{"id": "case-1", "prompt": "Stimulus only", "expected": "External answer key", "scoring": "External scoring rule"}],
  "repetitions": 3,
  "memoryTokens": 4096,
  "guideCharacters": 2000,
  "disabledPercent": 0,
  "maxModelCalls": 18,
  "maxCostUSD": 0,
  "authority": "proposal_only"
}
```

`kind` is `observed_issue` or `exploration`. Observed issues require at least one exact evidence pointer with a hash. Explorations may have no evidence; never invent an incident or receipt. Hashes bind the cited bytes but are not source verification by the receiver. `agentID` uses `agent://guth/<canonical-id>`; the retired `sol` identifier is not accepted. `family` is one of Memory, Evidence, Reasoning, Tools, Efficiency, Lineage.

All required strings are nonempty. General string cap 8,000 characters; title cap 120; model and agentName cap 200; arrays controls/metrics/notebookPrompts have 1–12 nonempty strings; evidence has 0–12 items; cases has 1–20 entries with unique IDs. Repetitions 1–20, memoryTokens 256–65,536, guideCharacters 100–32,000, disabledPercent in {0,25,50,75}, maxModelCalls 1–10,000 and at least cases × repetitions × 2, maxCostUSD finite 0–1,000. Budgets describe a request and grant no spending authority. Zero proposed cost means a no-spend plan. No secret-bearing payloads or unapproved private source excerpts.

The packet ID is the stable draft-plan ID in Labs. Identical retries are duplicates; changed bytes with the same ID are a conflict. Corrections get a new ID and mention the earlier proposal in the situation or evidence. Expected answers/scorers stay separate from prompts for any later execution.

Native intake maps the packet to a TrialPlan, preserves the proposal context and source pointers in notebook text, and keeps `queued=false`. It never invokes providers or edits the originating agent. The local inbox receipt proves custody only; a device intake receipt proves draft import only.
