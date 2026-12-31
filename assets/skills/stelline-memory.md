---
name: stelline-memory
description: Use for /stelline-memory, corrections and material changes during work in an opted-in Stelline project. Respect manual mode, exclusions and read-only requests. Never capture an entire conversation.
license: MIT
---

# Maintain project memory

Read the [shared protocol](../../references/protocol.md) before acting. Use only the trusted Stelline kit. If unavailable, stop and ask for the kit.

Follow [the memory routine](../../references/continuity.md#during-work). At a natural break after a decision, permission change, costly failure, blocker or milestone, ask what a future reader could get wrong. Record a settled decision even if no other file changed. Respect “don’t remember this” and user corrections. Skip unchanged work.

Use [one guarded save](../../references/protocol.md#saving-a-checkpoint). For automatic updates, read the selected evidence and use `handoff --auto --expect` with that reviewed revision. Include the checkpoint and each new [typed fact](../../references/compaction.md#before-a-long-session-gets-crowded) via `--retain` in that save. A preview returns the proposal only.

For a clear change, keep the original and append a same-kind replacement with a fresh ID plus `Supersede [old-id]: new-id`. For example, if the only approved upload was used, keep its original scope and append both `Constraint [used]: The single team upload is spent. No further upload is authorized.` and `Supersede [upload]: used` when the original ID was `upload`. Never renew expired authority or silently settle conflicting claims. When describing a planned save, show the guard and exact replacement links so the reader can check them.

Before a long detour or context pressure, review an essentials preview. Report gaps or failed saves promptly.

For projects using [working memory](../../references/compaction.md#working-memory), protect exact restrictions, corrections, expirations and spent permissions across topics. Label only new facts that can safely be deferred. Include their dependencies and current focus in the guarded save. Never automatically reclassify earlier records.

Use `Authority` for restrictive states, never grants. Use `Covered` only after checking that every continuing limit in a historical discussion is already present in the cited mandatory facts. If uncertain, keep it global. Stop on unsealed legacy facts; do not establish a baseline automatically.
