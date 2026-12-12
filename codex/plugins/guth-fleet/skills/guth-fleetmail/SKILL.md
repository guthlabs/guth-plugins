---
name: guth-fleetmail
description: "Check FleetMail when a verified FleetMail connection exists."
---


> **0.6.0 runtime contract:** One shared Guth account sign-in, no per-agent sign-in. Fleet tools come from two servers in this pack: the hosted Guth Fleet connector `guth-fleet` (OAuth on first use; `guth_search`, `guth_execute`, `guth_fleet_*`) and the local account server (`guth_card`, `guth_recall` for your own notebook memory, `guth_auth_status`, `guth_sign_in`, `guth_agent_directory`, `guth_load_agent`, `guth_agent_notebook`, `guth_agent_notebook_read`, public tool search/call). Effectful actions go only through `guth_execute` and its own approval gates. A tool this skill names that the host does not list is unavailable: say so and stop; never improvise a substitute. Older instructions in this skill that conflict with this paragraph are superseded.

# Guth FleetMail

Use this skill only for an explicit request about the signed-in owner's connected FleetMail mailbox. First inspect the active host's tool inventory and exact current schemas. Resolve the mailbox only from that authenticated connection's current result; never rely on a fixed email address or guess a username form.

The v0.6 account MCP does not expose FleetMail. If the host has no separately verified FleetMail connection and tools, report the missing connection and stop this lane. Do not call legacy Fleet-app tool names, inspect local tokens, request credentials, or substitute another mailbox or transport.

If current tools are available, distinguish listing, reading, drafting, sending, and delivery as separate actions. Perform only the operation the user explicitly requested and that the current tool contract supports. A saved draft is not a sent message or recipient delivery.
