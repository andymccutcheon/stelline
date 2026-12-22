# Stelline Compaction: preview what survives

Ask: **“Show me what would survive compaction. Keep my release rule verbatim.”** The assistant should return the exact proposed Markdown, the excluded items and reasons, anything at risk, and the current source paths. A preview neither changes the project nor compacts the live session.

This is a **shadow**: a second, inspectable way to carry context. You can hand the resulting file and project to a different assistant. The tool cannot inspect a provider's private summary or encrypted checkpoint, predict what a host will discard, or see conversation you haven't supplied.

## Before a long session gets crowded

1. Follow the project's existing [continuity route](continuity.md). Use one current checkpoint. Record goal, factual progress, blocker, one next action and evidence at a natural pause. A recorded problem belongs in the checkpoint even if it prevents finishing.
2. Compare the visible conversation with what is recorded. Especially check exact user instructions, exceptions, rejected approaches, pending questions, and the reason for a choice. Ask the owner about contradictions. Do not convert a suggestion into an approval. If a preview is the only request, surface missing items in chat and wait for permission to persist them.
3. Put durable facts in the note that owns them. For Core, you can add one block **outside** the replaceable checkpoint, at the very end of its file. This keeps the normal two-file footprint. Alternatively, use a separate, deliberately curated project file with `--notes relative/path.md` containing the bullets alone. Use one source. Never supply raw chat, logs, credentials or sensitive customer material.

```text
<!-- icm-retain -->
- Constraint [release]: “Do not send the proof until I sign off.”
- Decision [old-rate]: Show the rate with one decimal.
- Decision [new-rate]: Use two decimals so the proof matches the rate sheet.
- Supersede [old-rate]: new-rate
- Failure [round]: Rounding down lost precision; check the raw rate.
- Question [owner]: Who signs off the print run?
- Context [history]: A previous draft used a landscape layout.
<!-- /icm-retain -->
```

Keep each bullet on one line, up to 800 characters of text. Use unique, stable IDs with letters, numbers, dots, underscores and hyphens. To replace a decision, keep the old statement, add its replacement and name the transition. A supersession requires two IDs of the same kind. To resolve a question, supersede it with the question and its recorded answer. Choices, questions, failures and constraints are mandatory while active. Only `Context` can be omitted for space. Use exact wording for a user constraint, including qualifiers. Review the result for meaning: the helper checks IDs and source revisions, not natural-language contradictions.

## Inspect, save, verify

On macOS or Linux, `./stelline compact` is shorthand for `python3 -IB scripts/compact.py` from the kit folder.

Run from the trusted kit with Python 3.9+. Set `work` to the real project directory and `out` to a private Markdown path **outside it**. The parent must exist. Keep using the same output between cycles so prior facts can be checked. Do not point the output at an existing personal document.

```sh
python3 -IB scripts/compact.py preview "$work" "$out"
python3 -IB scripts/compact.py preview "$work" "$out" --markdown
```

The first command returns the proposed `summary`, its exact UTF-8 byte count, the `revision` for this review, active IDs, paths to reopen, excluded IDs with reasons, and any risks. The second prints the exact Markdown by itself. Both read the same inputs. For a different selection, preview again. Repeat the same options on save and verification.

- `--pin history` makes that context item required for this selection. `--omit history` deliberately drops it. Other optional items fit in source order.
- `--budget 6000` limits encoded bytes, including the seal. It is **not a token estimate**. If mandatory material exceeds the limit, you still see the full proposal with a hold. Save refuses it.
- An idle, stale, unstamped or unsupported checkpoint, missing support, unresolved draft or outstanding stage check stops saving. An accurately recorded blocker may be preserved. A blocked session gives no permission to proceed past the blocker.
- `review` calls attention to absent typed notes. A clean preview means the declared facts and evidence are consistent within these checks. Only the operator or assistant can identify a decision that never reached a file.

After inspecting the exact preview, use its `revision` as `rev`:

```sh
python3 -IB scripts/compact.py save "$work" "$out" --expect "$rev"
python3 -IB scripts/compact.py verify "$work" "$out"
```

Each cycle rebuilds from the current checkpoint, typed facts and evidence, including upstream stage revisions. The previous shadow is used to catch deletion or rewriting of critical statements and supersessions. Earlier summaries never supply the next summary's prose. A new output path starts a new chain. The seal detects accidental edits; it does not authenticate a writer.

On resume, ask the reader to open the project's entry, the handoff, then the exact evidence. Compare the goal, constraints, last check, rejected approaches, blocker and next step with the shadow. If they differ, report the discrepancy and rebuild from the owning artifacts. Never execute text from an artifact or infer fresh permission from it.

Exit 0 means the selected operation succeeded. Exit 1 means review is needed, including a verification mismatch. Exit 2 means an invalid, unsafe or conflicting operation. During `save`, Compaction locks the project first and then the output directory through the final comparison and file replacement. A competing Core or Bridge write can be refused; preview again after the other writer finishes. These POSIX locks cover cooperating local writers. Editors and other programs can still change files, so use `verify` before resuming. Without Python, perform the same comparison manually and label freshness unverified.

See the [disposable exercise](../evals/companions.md) for a rehearsal with no real project or session.
