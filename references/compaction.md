# Stelline Compaction: preview what survives

Ask: **“Show me what would survive compaction. Keep my release rule verbatim.”** The assistant should return the exact proposed Markdown, the excluded items and reasons, anything at risk, and the current source paths. A preview neither changes the project nor compacts the live session.

This is a **shadow**: a second, inspectable way to carry context. You can hand the resulting file and project to a different assistant. The tool cannot inspect a provider's private summary or encrypted checkpoint, predict what a host will discard, or see conversation you haven't supplied.

## Choose what to carry

During [ordinary work](continuity.md#during-work), choose the facts and make this comparison proactively from the trusted kit. User corrections and requests to keep or exclude details take priority. Apply the [memory setting](continuity.md#memory-setting) before any handoff update. Use the project's existing selection when one is specified. Otherwise start with an **essentials preview** before a restart or when the conversation is getting long:

```sh
./stelline compact preview "$work" --essentials
```

Use the project folder as `work`. If a private summary already exists, include its path after `"$work"` so prior facts are checked. For a separate curated source, include `--notes` on every invocation. Without a helper, make the same comparison in chat and label freshness unverified.

1. **Preserve** exact active constraints, scoped exceptions, decisions with their reasons, failures worth remembering and open questions. Compare them to the visible conversation. Check the goal, actual progress, evidence, blocker and next safe action. Represent unresolved conflict as a question or blocker; never settle it by guessing.
2. **Record changes explicitly.** For example, after a single permitted export, keep the original `Constraint [once]` and add `Constraint [spent]: The one internal proof was exported. No further export is authorized.` plus `Supersede [once]: spent`. Include the exact scope of any still-active restriction. If expiry is uncertain, hold the action. The helper cannot determine whether permission has expired.
3. **Trim optional context.** `--essentials` excludes every unpinned `Context` item, even when there is room. Inspect `excluded` and `risks`. If a detail changes the next step, preview again with `--pin ID` or record it under the right mandatory type within the project’s memory rules. Never squeeze out a required fact to hit a budget. Leave logs and repeated exploration in their original locations.
4. **Check the result.** Can a reader identify the current decision, what failed, what is forbidden or pending, and what to do next? If anything is missing, say so. Only update authorized sources, then preview again. Never chain summaries together. Skip redundant saves. An automatic review gives no authority to save a separate file or trigger the host's live compaction.

For an explicit preview request, show the exact proposal, exclusions and risks. For a routine check, report meaningful changes or gaps briefly and keep the preview available for inspection. A preview alone leaves no persistent summary. Save a reviewed copy only to a private destination the operator has authorized. Repeat `--essentials` and any pins on save and verify.

## Before a long session gets crowded

1. Follow the project's existing [continuity route](continuity.md). Use one current checkpoint. Record goal, factual progress, blocker, one next action and evidence at a natural pause. A recorded problem belongs in the checkpoint even if it prevents finishing.
2. Compare the visible conversation with what is recorded. Especially check exact user instructions, exceptions, rejected approaches, pending questions, and the reason for a choice. Ask the owner about contradictions. Do not convert a suggestion into an approval. If a preview is the only request, surface missing items in chat and wait for permission to persist them.
3. Put durable facts in the note that owns them. For Core, the assistant maintains one block **outside** the replaceable checkpoint, at the very end of its file. The [combined checkpoint update](continuity.md#optional-single-file-helper) adds these lines with `--retain` in the same file. For manual mode, do this only on request. Alternatively, use a separate, deliberately curated project file with `--notes relative/path.md` containing the bullets alone. Use one source. Never supply raw chat, logs, credentials or sensitive customer material.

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

Keep each bullet on one line, up to 800 characters of text. If exact wording won't fit, keep it at an authorized source, record a reference and flag the gap for review. Don't truncate a restriction. Use unique, stable IDs with letters, numbers, dots, underscores and hyphens. To replace a decision, keep the old statement, add its replacement and name the transition. A supersession requires two IDs of the same kind. To resolve a question, supersede it with the question and its recorded answer. Choices, questions, failures and constraints are mandatory while active. Only `Context` can be omitted for space. Use exact wording for a user constraint, including qualifiers. Review the result for meaning: the helper checks IDs and source revisions, not natural-language contradictions.

## Working memory

**Optional, for growing projects.** Use `--working` instead of `--essentials` for a task-specific view. The complete facts and links stay in the same Markdown block. No database, new project file, background job or automatic archival. `--essentials` continues to show all active mandatory facts and every supersession link.

Try this from the trusted kit in a **new disposable directory**. The example adds reviewed topics while saving new facts. For a real project follow its [memory setting](continuity.md#memory-setting) and use its existing route.

```sh
work="$(python3 -IB -c 'import os, tempfile; print(os.path.realpath(tempfile.mkdtemp()))')"
printf 'Survey: nesting pairs\n' > "$work/count.md"
./stelline init "$work"
./stelline handoff "$work" --file count.md
# Copy the returned revision into rev before continuing.
./stelline handoff "$work" --file count.md --expect "$rev" \
  --goal "Review exhibit" --progress "Count checked" --next "Ask curator" \
  --blocker "Curator review pending" --focus label \
  --retain 'Constraint [print]: Do not print until the curator signs off.' \
  --retain 'Decision [unit]: Count pairs because the survey counted nests.' \
  --retain 'Recall [unit]: label,report' \
  --retain 'Needs [unit]: census' \
  --retain 'Failure [census]: The old table counted each pair twice.' \
  --retain 'Recall [census]: survey' \
  --retain 'Decision [voice]: Earlier approval was for one internal audio proof in the small room.' \
  --retain 'Recall [voice]: audio' \
  --retain 'Covered [voice]: proof' \
  --retain 'Context [proof]: One internal proof used. No repeats.' \
  --retain 'Authority [proof]: spent'
./stelline compact preview "$work" --working --markdown
./stelline compact preview "$work" --working --scope audio --include unit
./stelline compact history "$work" --id voice --current
./stelline compact guards "$work"
```

The label preview includes `unit`, its dependency `census`, the printing rule and the spent exception. `voice` is recoverable by topic or ID. The second preview includes both the audio and the requested label decision. History returns original rows, replacements and the effective ID as **historical data**, never renewed authority.

### Current restrictions and historical approvals

The working view lists **limits and protections** separately from **task facts**. Record the exact scope, wording, expiry and supporting evidence. The labels below describe how to read those facts. They cannot establish permission.

- `Authority [proof]: spent` makes the complete fact mandatory across topics. The only states are `restricted`, `pending`, `spent`, `expired` and `revoked`. State is recorded, never inferred from dates or keywords. Replacing a labeled fact requires an explicit state on its effective successor. Use `Protect [id]: always` for other facts that must travel with every task.
- `Covered [voice]: proof` records a review: the historical discussion can be deferred because **all** its continuing limits are already recorded in `proof`. Each cited ID must be a distinct `Constraint` or a fact with an `Authority` label. A comma-separated list is allowed. `Covered` requires `Recall`; it cannot defer an active constraint, authority state, protected fact, dependency or requested ID.
- Only use `Covered` when you can identify and check the governing facts. Never apply it in bulk to suppress warnings. If an instruction or limit is unique, disputed or unclear, keep the original global. The helper checks references, not whether the words mean the same thing.
- If a cited restriction is superseded, the old review no longer suffices. The audit lists `outdated` IDs. A working view that would omit such a record holds. Include the record for this review, protect it permanently or, after an authorized review, append a corrected replacement with its own labels. A replacement never inherits an exemption.

For a small lookup, `compact history "$work" --id ID --current` resolves even an old ID and returns only its current fact and directives. `--brief` instead keeps the entire connected lineage. Both omit path inventories and count risks; the ordinary command lists them. All three check every declared path. Use the working view for transitive dependencies and protections.

### Selecting safely

- **Always carry:** every active `Constraint`, every protected fact, and active decisions, failures and questions without a `Recall` label. Use `Protect [id]: always` for an exact instruction, user correction, scope, expiry, spent permission, unresolved conflict or other information that must accompany every task, regardless of type. Protection follows replacements. Never bury restrictions in ordinary optional `Context`.
- **Recall by topic:** `Recall [id]: label,report` is an explicit determination that it is safe to defer this fact outside those topics. Never mark constraints or active restrictions for deferral. Keep uncertain records global. `--auto` cannot add `Recall` or `Covered` to an existing fact. Review older records explicitly before appending such directives in an authorized update; do not rewrite them. `Protect` always wins. A replacement needs its own review before deferral.
- **Dependencies:** `Needs [id]: other,another` pulls in effective replacements and their transitive requirements even across topics. A dependency loop includes each fact once. Supersession cycles, duplicate directives, missing IDs and unknown topics are errors. Names are case-sensitive IDs; use commas without spaces. A replacement owns its own dependencies.
- **Choose scope:** `--focus label,report` on a handoff save sets that checkpoint's focus; omitting it on a later save resets to broad coverage. Repeat `--scope TOPIC` on a working preview to override it. With neither, all mandatory facts are included. `--include ID` adds the current version even for an old ID. Ordinary `Context` remains optional unless selected, protected, needed or pinned. `--pin` and `--omit` take active Context IDs only. Never determine permission from keywords or age.
- **Evidence:** the working text shows the entry and memory source, and up to three evidence files by default. For larger lists use `--evidence PATH` (repeatable) to show selected declared paths. All declared files and stages still undergo validation. Inspect `referenced` versus `shown` in the JSON report. A stale file puts the preview on hold, even when its path is outside the view.
- **Audit and compare:** use `audit "$work" --brief` for counts, ordinary `audit` for inline IDs and topics. For curated notes, pass `--notes FILE` to every compaction command, including history. Use the full JSON preview for the exact exclusion list. Compare restrictions against the conversation and owning files, especially before switching topics. A classifier cannot establish the meaning of arbitrary prose.

As a backstop, `--working` holds when an omitted active row contains common English indicators such as “permission”, “spent” or “do not” without valid reviewed coverage. This check can miss restrictions or flag harmless history. It never grants permission or automatically reveals the omitted text. Inspect the source, then use `--include ID` for that review or explicitly protect the fact in an authorized save. Reviewed labels and exact wording remain essential in every language.

### Budgets and recovery

The default 6,000-byte cap includes Markdown, source revision and seal. `--window N` additionally targets about 1/16 of the model window, capped at 3,000 estimated tokens (three UTF-8 bytes per token). `--available-tokens N` further limits the **text alone** to N bytes as a conservative allowance for byte-fallback tokenizers. Subtract instructions, conversation, tools, framing, retries and output room before supplying N. These are sizing aids, not provider token counts. The smallest cap wins.

`--brief` removes growing inventories from preview JSON. Only `ready` includes the summary. A `hold` or `overflow` returns exit 1, counts and, when feasible, the entire set of explicit constraints and protections as **incomplete, unverified diagnostics**. Never use these as a summary. Run the ordinary preview locally to inspect the full required proposal and risks. Nothing truncated can be saved. With no typed facts, the working view holds for review.

**When the full preview won't fit:** if size is the only issue, the brief returns `page_cursor`. Repeat the same working preview with `--page "$page_cursor"` instead of `--brief`, or begin a fresh reading with `--page first`. Use the same scopes, evidence, notes, pins and prior shadow. Each response contains whole `rows`, `start`, `total` and `next`. Pass `next` to `--page` until it is null. Read from position zero without gaps. Each row contributes its UTF-8 text followed by one newline. Joining the pages gives the exact complete Markdown, including its seal. `status: page` is a partial read, never a save revision. A changed source or selection invalidates the cursor.

**When the evidence needs review:** `compact guards "$work"` shows just explicit constraints, protections and restrictive states. If the brief supplied `guard_cursor`, use `--cursor "$guard_cursor"` to check that same revision. Follow `next` with `--cursor`. On stale or unsealed input these are diagnostics (exit 1), with no claims about progress. If the source cannot be trusted, go back to the original files. Never act on a page, an old approval or an incomplete set of safeguards.

```sh
./stelline compact preview "$work" --working --page first --budget 1800
./stelline compact guards "$work" --budget 1800
```

Both commands measure the row text, excluding JSON framing. Increase the page budget or open the source if even one row cannot fit. Paging limits the size of a single read; reading every response costs more than reading the same Markdown once. Use the ordinary view when it fits. If you cannot keep all applicable restrictions in view, hold the affected action.

Keep a **separate** external path for working shadows. Repeat the same options for save and verify. The working seal also records a digest of the ordered history prefix, including deferred and retired facts. Appending is allowed; rewriting earlier rows or dropping a previous pin without an explicit `--omit` holds the next save. A prior working shadow cannot be overwritten by a broader mode. Losing the shadow loses this comparison. Always recheck at resume; a host can shorten or reuse summaries after preview.

### Compatibility

Existing v2 notes remain readable. New helper saves with inline facts bind the retention block to the checkpoint. Older inline facts without that digest are `unsealed`: audit flags the gap, broad previews carry a review advisory, and working previews and automatic saves stop. External `--notes` used for selective views must be included in the checkpoint's verified `--file` evidence.

**Establish a baseline only on request.** Preserve a backup, read `./stelline handoff "$work"` and keep its revision. Compare the complete old history and evidence with trusted sources, including all restrictions and spent exceptions. If anything is missing or uncertain, reconcile it first. Once explicitly approved, `./stelline handoff "$work" --seal --expect "$revision"` adds the digest to an intact checkpoint without changing facts, state or evidence. Reopen and audit. It cannot detect a deletion that happened before the first baseline. The backup retains the original format.

Outside edits, including deletion of a retired fact, can now stop audit, preview and save. Restore the original bytes from a trusted copy, then append corrections by ID. For a deliberate manual reconciliation, preserve a backup, compare the complete history, remove the obsolete `Retention` row and checkpoint snapshot stamp, then review and reseal with an explicitly requested ordinary handoff save. Never do this automatically. These digests detect drift, not malicious writers.

Only introduce `Recall`, `Needs`, `Protect`, `Authority` and `Covered` after upgrading every helper that reads the project. Older helpers reject unknown bullets or more than 500 facts. To stop using selective views, use `--essentials` with the new kit and a separate output. Keep all source records. The helper now uses the existing 4 MiB per-document limit instead of a 500-record cutoff; there is no automatic file splitting. With only a text editor, follow the links manually and include all uncertain facts.

## Inspect, save, verify

On macOS or Linux, `./stelline compact` is shorthand for `python3 -IB scripts/compact.py` from the kit folder.

Run from the trusted kit with Python 3.9+. Set `work` to the real project directory and `out` to a private Markdown path **outside it**. The parent must exist. Keep using the same output between cycles so prior facts can be checked. Do not point the output at an existing personal document.

```sh
python3 -IB scripts/compact.py preview "$work" "$out"
python3 -IB scripts/compact.py preview "$work" "$out" --markdown
```

The first command returns the proposed `summary`, its exact UTF-8 byte count, the `revision` for this review, active IDs, paths to reopen, excluded IDs with reasons, and any risks. The second prints the exact Markdown by itself. Both read the same inputs. For a different selection, preview again. Repeat the same options on save and verification.

- `--pin history` makes that context item required for this selection. `--omit history` deliberately drops it. By default, other optional items fit in source order. With `--essentials`, only pinned context joins the required material.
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
