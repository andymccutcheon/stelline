---
name: stelline-compact
description: Use for /stelline-compact, requests to see what survives compaction, or saving and verifying a Stelline summary. Never trigger a provider’s live compaction.
license: MIT
---

# Preview a portable summary

Read the [shared protocol](../../references/protocol.md) before acting. Use only the trusted Stelline kit. If unavailable, stop and ask for the kit.

Use [Stelline Compaction](../../references/compaction.md). Default to read-only `./stelline compact preview "$work" --essentials` unless the project specifies a selection. Include any prior summary path and curated notes where applicable. Compare the exact text to active decisions, constraints, spent permissions, failures and open questions in the visible session. Show the proposal, byte count, excluded IDs and reasons, risks and gaps. A host’s internal summary is unknown.

Do not rewrite a handoff during preview. Keep required facts even when over budget. For an explicitly approved save, preview with the private external destination, bind the save to that reviewed revision and verify with the same selection. Stop on drift or a failed check. Without tools, label a hand-prepared preview unverified.

For a requested [working view](../../references/compaction.md#working-memory), check the current focus and use `--working` instead of `--essentials`. Recheck the topic on task changes. `--brief` is a size and readiness check; inspect full exclusions for review. Held diagnostics are incomplete; never treat them as a verified summary.

If the brief returns `page_cursor`, read the same selection with `--page` and follow every `next` in order. A `guard_cursor` is for `compact guards --cursor` only. Restart on drift. Never treat partial pages as permission, a complete handoff or a save revision.
