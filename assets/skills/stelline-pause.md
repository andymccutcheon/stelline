---
name: stelline-pause
description: Use for /stelline-pause or an explicit request to pause an opted-in Stelline project with a resumable handoff. Excludes finishing, Git operations and saving a separate summary.
license: MIT
---

# Save a checkpoint and stop

Read the [shared protocol](../../references/protocol.md) before acting. Use only the trusted Stelline kit. If unavailable, stop and ask for the kit.

Follow [Core](../../references/continuity.md#optional-single-file-helper). A direct request to save a pause is an explicit checkpoint request, including in manual mode. If the user only wants to stop without saving, stop. Respect read-only instructions.

Use [one guarded save](../../references/protocol.md#saving-a-checkpoint) for pending progress and facts. Keep the verified result, blockers, exact limits and paths the next reader must check. Preserve evidence for unresolved work. State one concrete next step. Do not turn an unchanged finished task into a new pause.

Read the result back. State whether the checkpoint was saved, unchanged or refused and why. Stop without `--finish`, staging, committing, pushing or triggering compaction.
