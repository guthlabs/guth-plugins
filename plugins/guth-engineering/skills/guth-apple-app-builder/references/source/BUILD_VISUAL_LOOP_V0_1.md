# Tim deterministic build and visual loop v0.1

Status: `PROPOSED / EFFECTS HELD BY ACTIVE TASK`

1. Resolve one approved app manifest, exact source root, writer, branch/worktree
   state if applicable, target device/simulator, and held effects.
2. Retrieve only the Apple and Guth evidence routes needed for the concrete
   build question; cite exact sources in the plan.
3. Freeze the authorized file list and expected user-visible result before
   editing. Stop on another active writer or source drift.
4. Edit only the authorized source. Preserve unrelated work.
5. Build with the existing project/toolchain settings. Do not change signing,
   App IDs, entitlements, certificates, runtimes, or caches without authority.
6. Run the bounded deterministic tests named by the manifest/evaluation.
7. Install and cold-launch the exact build on the named real target or
   simulator. Compilation alone is insufficient.
8. Capture full-resolution evidence for every changed state, including
   keyboard, safe area, drawer, scrolling, overlay, rotation, and accessibility
   states implicated by the change.
9. Compare against frozen behavior and source contracts. Make at most one
   bounded self-repair pass unless the owner authorizes a larger loop.
10. Issue a receipt separating source custody, build, tests, installation,
    visual evidence, unresolved defects, and real effects.

Stop immediately on source-owner conflict, signing/entitlement prompt,
credential request, provider/database route, unexpected target, unbounded
cleanup, or a requested effect outside the active task.
