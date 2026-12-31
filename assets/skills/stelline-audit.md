---
name: stelline-audit
description: Use for /stelline-audit or requests to find stale Stelline memory, missing evidence, inconsistent decisions or expired permissions. This is read-only. For a dependency map use Stelline Architect.
license: MIT
---

# Check project memory

Read the [shared protocol](../../references/protocol.md) before acting. Use only the trusted Stelline kit. If unavailable, stop and ask for the kit.

Do not change files, update a checkpoint, run project code or repair a problem during an audit. Use [the audit procedure](../../references/continuity.md#read-only-audit). Check the owner and current evidence. Run `./stelline audit "$work"` from the kit if available. Inspect the handoff even if structural checks pass.

Compare active decisions with one another, the latest instructions and current sources. Follow supersession chains, verify dates and one-use permissions, and distinguish a stale claim from a changed but correct file. Verify supplied summaries separately. Review only relevant material.

Check `retention` and any `outdated` citations. Confirm that each [coverage link](../../references/compaction.md#current-restrictions-and-historical-approvals) actually preserves the restriction. Treat an unsealed history as an evidence gap; do not seal it during audit.

Return findings in order of risk. For each, give a safe path or fact ID, the discrepancy, affected action and smallest next check. Include unaffected work and anything you could not verify. If clear, state the limits of the review. Never quote secrets.
