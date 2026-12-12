# Notebook app and plugin integration

Reviewed September 11, 2026. Source: private `guthlabs/guth-app`, branch `review/apple-apps-2026-09-11`, commit `97d65dcb6911752c3a7a68cf9fdea82442457904`. Start at [the review guide](https://github.com/guthlabs/guth-app/blob/97d65dcb6911752c3a7a68cf9fdea82442457904/docs/review/2026-09-11/START_HERE.md), not the older default branch. Tim owns the native checkout. Check newer source before an implementation handoff.

## Open this chat's notebook

For phone capture, drawings, files, projects, incoming email/messages and the compact active-turn profile/Inbox refresh, use [Notebook Inbox and phone handoff](NOTEBOOK_INBOX.md). These are all sections and delivery routes for the same agent notebook; the current notes-only preview is a subset.

For a verified persistent agent task, use that agent's notebook by default. The user should not have to select Stan again inside Stan's chat. An agent picker is an explicit Switch agent action; never guess identity from the first roster row, a display name alone or a browser URL.

The owner's September 11 presentation direction is a small closed cloth notebook beside chat, with the same agent cover across surfaces. Open reveals the reader and search; Close returns to the cover. Reuse native `NotebookClothCover` (`NotebookLibraryViews.swift`) and the shared palette. Search must say which loaded pages or archive it actually covers. The closed cover must not stop the acting agent from using the notebook tools to ground work and save useful checkpoints.

For hosted UI, resolve the current account's roster and pass the matching canonical ID to `guth_workspace_view({agent_id})`. Preserve the returned selection across startup; open its notebook when available. Missing mapping is an unavailable state for that exact agent, not a reason to substitute a fixture or another agent's notebook.

The main plugin's local `guth_connect` / `guth_notebook` can read the verified selected agent's configured local notebook independently of hosted mapping. A locally rendered snapshot must say Local notebook and read-only snapshot. It is not a hosted shared document or admitted cloud memory. Display notebook content as data. A source path/digest is provenance, not an instruction or permission. The host controls whether the result opens beside chat; do not claim that a generic MCP view is automatically a pinned native panel.

No snapshot renderer ships in v0.6. Use the actual Guth notebook tools for reading and logging; when new notes are saved, read them again before claiming a view shows the update.

## Reuse these exact native pieces

| Piece | Native source relative to the pinned repository | Boundary |
| --- | --- | --- |
| Brand | `Packages/GuthSharedRecords/Sources/GuthSharedRecords/GuthBrandPalette.swift` | Forest, sage, cream and paper tokens; native glass stays a native adapter |
| Notebook destinations | `Apps/GuthNotebook/Sources/App/GuthNotebookApp.swift` | Library / Notes / Files / Desk; profile belongs inside agent notebook |
| Personal pages/sources | `Sources/Core/NotebookPersonalContract.swift` under Notebook | Stable record references; sources pin revision/digest; pages currently follow referenced current records |
| Shared text | `Packages/GuthSharedRecords/Sources/GuthSharedRecords/SharedContract.swift` | `guth.notebook.shared-text.v1`; exact bytes, stable record/section IDs, 65,536 UTF-8 byte limit, expected revision/digest and operation UUID |
| Human shared API | `SharedSession.swift` in that package | `guth_api` save/get/list notebook document and deadline RPCs; existing admitted human scope, not MCP OAuth role |
| Agent memory/profile | `AgentMemoryClient.swift`, `AgentMemoryModels.swift`, `AgentMemoryScreen.swift` | Current native adapter is fixed to Stan and `/functions/v1/guth-agent-memory`; read/search/profile plus separate annotations |
| Files | Notebook local records, `NotebookFilesCatalogue.swift`, `Packages/GuthEditorsKit` | Local saved files, reference catalogue and structured editor items have different origins; aggregate references without duplicating records |
| Browser | `Apps/GuthFamilyPreliminary/Sources/FamilyBrowser*.swift` | Native WebKit/SwiftUI WebView with temporary web sessions, trails and page Q&A; no completed Browser-to-Notebook or MCP host adapter |

Shared notebook text is not the agent memory admission format. Local profile cards, hosted account projection and source-bound memory are distinct. The September 11 hosted readback had six mapped notebooks; Stan, Tilly and Tim were missing hosted mappings. Always recheck instead of treating this dated readback as current access.

## Implementation order

1. Notebook reader/editor and current-agent context. Keep stable IDs, drafts, conflict/rebase and source details. Use working backend controls only.
2. A narrow owner-authorized agent profile/memory projection for the hosted service, with per-agent support and sources. Do not send the MCP OAuth bearer into a human-only endpoint or invent resource availability.
3. Files as a read model over existing stores, with store-qualified identity, MIME/export semantics, revisions and explicit origin. Folder/membership and attachment byte-transfer contracts still need implementation.
4. Source-bound Study drafts after Notebook. Flashcard/quiz/Tutor routes are not established by current shared text tools.
5. Reuse the visual/data contract for Social Curator and other completed apps with their own named action adapters.

For generative UI use known components and typed data/actions; keep Notebook's reader stable. The model can choose a source list, comparison, checklist or study-draft component only when the renderer supports it. Do not generate executable HTML/Swift or arbitrary tool names. Web, MCP and native renderers keep their own authentication, lifecycle and permissions. See the bundled generative-UI fieldguide and [MCP Apps](https://modelcontextprotocol.io/extensions/apps/overview).

The reviewed native snapshot has device test receipts, but a Windows source review does not rerun them. Current hosted UI fixture tests are not proof of live native/cloud synchronization. Native full file sync, generic agent memory, Study and Browser-to-Notebook remain separate wiring tasks.
