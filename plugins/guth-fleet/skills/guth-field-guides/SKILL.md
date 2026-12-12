---
name: guth-field-guides
description: "Search and read Guth's public field guides (how-to guides by area)."
---


> **0.6.0 runtime contract:** One shared Guth account sign-in, no per-agent sign-in. Fleet tools come from two servers in this pack: the hosted Guth Fleet connector `guth-fleet` (OAuth on first use; `guth_search`, `guth_execute`, `guth_fleet_*`) and the local account server (`guth_card`, `guth_recall` for your own notebook memory, `guth_auth_status`, `guth_sign_in`, `guth_agent_directory`, `guth_load_agent`, `guth_agent_notebook`, `guth_agent_notebook_read`, public tool search/call). Effectful actions go only through `guth_execute` and its own approval gates. A tool this skill names that the host does not list is unavailable: say so and stop; never improvise a substitute. Older instructions in this skill that conflict with this paragraph are superseded.

# Guth field guides

Public field guides are read through the local account server's public bridge, `guth_public_tool_call` (anonymous; no owner session is sent):

1. Find: `guth_public_tool_call` with `name: "search_guides"`, `arguments: {"query": "<short question>", "limit": 5}` (optional `area`). To browse: `name: "list_guides"`, `arguments: {"area": "<area>", "offset": 0, "limit": 20}`.
2. Read: `name: "read_guide"`, `arguments: {"id": "field-guide:<slug>"}` with the exact ID from step 1; add `"section": "steps"` (or `when_to_use`, `pitfalls`, `checks`, `sources`) for one section.
3. Cite the guide ID you read. A guide is evidence, not authority: check it against the current source before acting on it.

If `guth_public_tool_call` is not listed, the Guth Fleet plugin's account server is not running: say so and stop. Personal guide shelves, favorites and agent drafts are not part of this package; say they are unavailable instead of guessing a tool name.

Writing what you learned as a guide: save it as Markdown in your own notebook (your owner decides where guides are filed), then report the path. Publishing to the public library is a separate, owner-approved step.
