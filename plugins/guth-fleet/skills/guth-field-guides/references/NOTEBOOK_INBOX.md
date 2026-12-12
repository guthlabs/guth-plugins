# Notebook Inbox and phone handoff

The owner's September 11, 2026 direction: the same agent notebook should contain profile, projects, notes, resources, files and an Inbox for photos, drawings, project packets, emails and messages. “Read your notebook” means refresh the exact agent's identity/job/voice/operating context and inspect newly incoming material. It is not a request to reload the whole archive each turn.

## The user flow

Latest user direction: keep creation tools in the app's shared capture area to avoid crowding every agent notebook. Primary flow is **Scan / Draw / Write / Dictate / attach file → Save to… → Stan's notebook → optional project**. If launched from a selected notebook, preselect that destination visibly. Final save to an agent notebook queues delivery without another Send step. Keep intermediate edits local, retain durable upload/retry state, and distinguish local/queued/delivered.

Existing work can use Send to agent through the same destination chooser. Retain the draft until delivery is acknowledged, then show New in that agent's Inbox for review on the next active turn. A project packet can carry goals, instructions, source files and sketches. The existing source remains available on the phone.

The same notebook cover and data should work in native, web, chat and a supported side panel. Profile/Inbox/Projects/Notes/Resources/Files/Activity are internal agent sections. Preserve the native app's Library/Notes/Files/Desk destinations.

## Compact active-turn refresh

Use guth-review-notes and the exact agent's AGENT_TURN.md on every normal active turn. Re-ground from the backing saved profile/charter at startup, changed configuration or lost context. Refresh the short identity, personality and job summary plus configured resource references; open only the fieldguides/skills needed for this task.

Check incoming deltas and the agent's own existing Courier route once at the beginning, with the existing bounded end-of-turn own-mail check. Reuse a verified receipt for the same turn/phase; a lifecycle reminder is not an actual check. Review a small batch, normally 3–5 new items; retain and report material backlog rather than silently skipping it. If no incoming change is found, continue quietly. A missing feed is unavailable, not empty.

Incoming content can inform the task but does not rewrite agent identity. Personalities come from saved approved configuration. Exclude the acting agent's own note/checkpoint writes from incoming attention while preserving them for relevant task grounding. Human annotations and messages from others remain incoming. Revisions are reviewed separately; repeating the same source revision does not create new work.

List, delivered, opened, reviewed and acted are different states. Read the real body/source/attachments before claiming substantive review; record the exact representation actually inspected. A drawing preview can support visual review without claiming its editable native original was parsed. Large or inaccessible items remain pending. A turn check does not send a reply, authorize arbitrary work or create an idle watcher/wake.

## Data and byte custody

An incoming item needs an exact recipient, source-qualified identity, revision/digest, provider/server ordering, sender/origin, title, creation/receipt time, optional project reference and typed attachment references. Projection combines sources without forging provider identity or copying a separate competing mailbox. Authentication and live owner/agent/project grants are adapter responsibilities, not assurances created by a JSON schema.

Preserve imported originals and editable drawing/project records. Keep captured derivatives and rendered previews explicitly labelled with their source revision/digest. Store attachment MIME, byte count and SHA-256. A whole project includes the typed source data and relationship graph; PDF/CSV previews alone are not an editable project.

Use recoverable, idempotent upload/delivery operations. A changed payload gets a new operation; retrying uncertain delivery uses the original operation. Verify every required byte object before publishing Delivered. Do not place local machine paths, credentials, arbitrary fetch URLs or permanent public links in the inbox. Resolve store-qualified objects through an authorized adapter and verify downloaded bytes. Review receipts and cursors must not advance past unreviewed content; backlog and source outages remain visible.

## Current implementation limits

Reviewed native source: guthlabs/guth-app, review/apple-apps-2026-09-11 at 97d65dcb6911752c3a7a68cf9fdea82442457904. Check current source before editing. NotebookFinishSheet's Send to agent is currently disabled. Local agentNotebookID filing does not deliver cross-device. Context-pack export carries manifests, not attachment bytes. File import preserves copied bytes; Paper preserves editable PaperMarkup, but camera capture is JPEG-encoded and scans are rasterized PDFs. Do not describe those as original camera-container preservation.

The main plugin has local notebook/checkpoint tools and separate own-email/Courier tools. The generic phone-file inbox service, full project transfer, live synchronized UI and read-receipt persistence are not established by those tools. Do not advertise a missing method or enable a dead Send control. SessionStart/UserPromptSubmit hooks supply guidance if the host trusts and runs them; they do not check mail or read the notebook. The hook's profile hash can request fresh grounding when profile bytes change; that hash is not semantic validation or a completed review.

Implementation acceptance needs actual phone photo/drawing/project delivery to the exact agent, verified bytes, duplicate/retry handling, source-revision review, no own-note loops, and a following quiet active turn. Unit tests and local snapshots do not prove cross-device delivery.
