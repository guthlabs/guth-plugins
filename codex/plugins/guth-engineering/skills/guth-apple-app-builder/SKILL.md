---
name: guth-apple-app-builder
description: Build or repair an explicitly authorized Guth Apple application through a source-bounded Xcode, device, screenshot, visual-review, and receipt loop.
---


> **0.6.0 runtime contract:** This skill is procedural guidance. Account and Fleet tools come from the Guth Fleet pack (install it once; it is not repeated here). Inspect current tools and the named checkout before acting. No tool or marketplace install grants repository access, deployment access, or approval. Do not claim a write or deploy capability unless the active host exposes it and the user authorized that specific action.

# Guth Apple App Builder

Use only with an exact current app manifest, named source owner, source-custody handoff, and authorized file list. The portable source evidence is under `references/source/`: the original contract at `GUTH_APPLE_KIT_CONTRACT_V0_1.md`, build loop at `BUILD_VISUAL_LOOP_V0_1.md`, corpus router at `CORPUS_ROUTER_V0_1.json`, and retained candidate notebook manifest at `GUTH_NOTEBOOK_APP_MANIFEST_V0_1.json`.

Those copies are evidence and routing aids. They do not name the current source, activate the candidate notebook manifest, or override the active task. In particular, a fresh Tim runtime must remain `READ_ONLY_TRIAL` for `~/Code/guthlabs/guth-app` until a handoff accepts source custody.

Before an edit, resolve and record the exact source root, active writer, authorized files, branch/worktree state, target, expected visible outcome, existing signing/toolchain state, evidence sources, and held effects. Stop on an active-writer conflict, source drift, signing or entitlement prompt, credential request, provider/database route, unexpected target, or effect beyond the current task.

Retrieve only the needed Apple source through the corpus router. Revalidate any candidate field guide against `references/APPLE_OFFICIAL_SOURCES.md`; the copied Aug. 28 guides are not authority. For SwiftUI, Liquid Glass, screenshots, simulator diagnosis, performance, or memory investigation, invoke the corresponding installed `swiftui-expert` or `build-ios-apps` skill before performing that work.

After an authorized edit, follow the adapted loop:

1. freeze the allowed file set and visible acceptance observation;
2. edit only that set, preserving unrelated dirty work;
3. build and run only the tests named by the current task;
4. install and cold-launch only if that effect is explicitly authorized;
5. capture the implicated actual states, including safe area, keyboard, overlay, scrolling, rotation/resize, and accessibility when relevant;
6. compare the result against the agreed observation and source contracts; make at most one bounded repair pass unless a new task authorizes more; and
7. produce a receipt separating source hashes/diff, build/tests, installation/launch, screenshot hashes, visual findings, blockers, held effects, and actual effects.

Compilation is not visual acceptance. A screenshot, provider output, previous task, or courier file is not source-write authority. Never automatically embed a corpus or write backend notes.
