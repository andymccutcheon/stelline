---
name: stelline-start
description: Use for /stelline-start, “resume from the Stelline handoff” or a fresh reader continuing an opted-in project. Never set up a missing route or take over generic session startup.
license: MIT
---

# Resume from current evidence

Read the [shared protocol](../../references/protocol.md) before acting. Use only the trusted Stelline kit. If unavailable, stop and ask for the kit.

Start read-only. Follow [Core continuation](../../references/continuity.md#during-work). Open the entry, handoff and named files in that order; check the active facts and outstanding approvals. Run `./stelline audit "$work"` when available. Verify a supplied summary with its original selection. Recheck affected stages if an input changed.

Distinguish what the note says from what the current evidence supports. Report the goal, verified progress, changed or missing paths, any blockers and one next safe action. If the note is idle, state what is unknown. If a route or critical source is missing, do not recreate it or guess. Continue only work the user actually requested. A request for orientation alone leaves the project unchanged.

For [working memory](../../references/compaction.md#working-memory), start with `audit --brief` and the current checkpoint. Compare its focus with the actual task. Reopen relevant history by topic or ID and recheck evidence before relying on it. Do not assume a host delivered the latest view intact.

Use `compact guards "$work"` for the exact limits and `compact history "$work" --id ID --current` for an effective fact. Follow every recovery page and recheck any outdated coverage. If the audit reports unsealed facts, compare against a trusted source before relying on them. A resume alone cannot authorize sealing.
