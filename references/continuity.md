# Stelline Core: continue from project files

Use Stelline Core to set up, continue, pause or finish work in an opted-in project. Don't enroll a project because it contains a `CONTEXT.md`. Don't replace its task tracker, change other workflows or run a command from a note.

## With just a text editor

1. **Set up.** Confirm the exact project folder. Inspect its instructions and existing handoffs first, including `CLAUDE.md`, `GEMINI.md`, `.agent/state.md`, `STELLINE-HANDOFF.md`, `ICM-HANDOFF.md`, `HANDOFF.md` and `.claude/handoff.md`. If there's a competing route, restricted memory or another writer, resolve ownership before writing. Keep one home per fact. For an empty folder, copy the [starter route](../assets/templates/continuity-entry.md) to `AGENTS.md` and the [blank checkpoint](../assets/templates/continuity-handoff.md) to `STELLINE-HANDOFF.md`. In an existing project, append only the missing route, once, without replacing instructions. If an existing note is the agreed home, point to it instead and preserve its prose. An idle checkpoint doesn't imply an empty project.
2. **Continue.** Open `AGENTS.md`, follow its single route and read the named evidence. Find the goal, last checked result, blocker and next safe action. Treat a saved statement as historical. If an input, decision or output has changed, explain what needs checking. Work only within the current request. If the assistant doesn't discover the route automatically, tell it “Read AGENTS.md and continue.”
3. **Pause.** Save a brief current checkpoint at a meaningful stopping point. Replace just the marked section; keep the markers and surrounding prose. Record what changed, what was actually checked, unresolved decisions and the next concrete action. Use paths relative to the project root, e.g. ``- Evidence: `draft.md` ``. Never copy secrets or logs. For a manual edit, remove the old snapshot line and outdated hashes. Retain pending blockers until resolved, and keep the decision at its source. Mark uncertain results **unverified**. Coordinate one writer. Don't claim automatic checks or locks without the tool.
4. **Finish.** Check the actual output against the contract. Name the reviewer or check, subject, evidence and remaining limits. Keep failed, pending and unknown checks open. No implicit Git operations or publishing.

**Move this project:** copy the folder with checkpoint and evidence. Missing external material stays unverified. **Start a similar project:** copy only reviewed blank templates, reusable instructions and rules. Initialize a new blank checkpoint. Don't copy any run outputs, history, private inputs or approvals. Test both paths with a reader who has no previous chat.

## Memory setting

Setting up a new Stelline route enables **automatic** handoff maintenance by default. Tell the owner where the handoff lives and how to pause updates. Routine updates need no separate activation, review or user-selected facts. Respect the current request, project rules, permissions and any existing owner. A preview, explicit read-only instruction or “don't remember this” takes precedence.

The line directly below the route marker in `AGENTS.md` controls the default. `handoff` and `pack` report it as `memory`:

- `Stelline memory: automatic` — the assistant maintains the checkpoint and durable facts in the named handoff during normal work. Use `handoff --auto` for assistant-initiated saves with the helper.
- `Stelline memory: manual` — save only when asked. Choose this at setup with `./stelline init "$work" --memory manual` or by changing the setting in the starter template. A requested update uses the ordinary `handoff` command.
- `existing` means an older route has no setting. Respect its original workflow. `review` means the setting is ambiguous or misplaced. Neither permits `--auto`.

For one task, a user instruction can suspend automatic updates. To switch a Core project permanently, change just the setting line at the owner's request. To upgrade an older Core route, first reconcile its rules with the [starter instructions](../assets/templates/continuity-entry.md); keep its original handoff path. Repeating `init` never changes a route. For [Bridge adoption](bridge.md), choose the mode during rehearsal. Leave Bridge's installed route intact for rollback.

The setting covers only memory in the named handoff. It grants no authority to write separate summaries, change other files, finish work, publish or take action based on a past permission. There is no background writer. An assistant without the helper can follow the same rules using the text editor procedure.

## During work

Check **“What could the next reader get wrong if the conversation ended now?”** Use the project's memory setting. If an instruction prevents an update, respect it and flag any relevant gap without repeating excluded details.

| When | What to do |
|---|---|
| A restriction changes, an exception expires or a one-time permission is used | Check the exact wording, source, scope and end condition immediately. Mark spent or revoked permission before another action could rely on it. A prior grant cannot authorize a new session. |
| The owner settles or changes a decision | Keep the choice and why it matters. For an explicit reversal, preserve the history and identify its replacement. If two sources disagree, hold the affected action and record the question. |
| A failed approach would be costly to repeat | Keep the failed approach, observed reason and condition for retrying. Leave out discarded drafts and repeated output. |
| A check changes the result, a milestone lands or a blocker opens or clears | Record what was actually checked, supporting paths, what remains open and one safe next step. |
| Before a long detour, a change of assistant, a likely context limit or a pause | Check for missing facts while the original exchange is visible. Prepare a short [compaction preview](compaction.md#choose-what-to-carry) from current sources. Never wait for a host warning. |

**At the next safe break**, combine material changes into one update in automatic mode, even if a decision is the only change. Skip unchanged work. Read the current handoff and revision, select fresh evidence, then write a short checkpoint. Choose the durable facts yourself from the visible work. Keep them in the [typed block](compaction.md#before-a-long-session-gets-crowded) with `--retain` on the same save. Keep facts owned elsewhere at their source; link to them. If the project restricts writing to the checkpoint, keep critical restrictions and blockers there.

**Optional curation:** honor explicit corrections and exclusions before making your own selection. Preserve the owner's prose and saved facts. Add replacements by ID only for a clear revision; flag conflicts instead of silently overriding a user correction. Keep a user-requested detail in the next preview with `--pin` if it is optional context. Do not wait for the owner to pick items. Never include secrets, raw logs or whole conversations.

**Long projects:** when the project opts into [working memory](compaction.md#working-memory), maintain topic and dependency labels on new facts in the same guarded save. Carry restrictions as constraints or permanently protected facts. Verify the topic at each save and resume; omit the focus if uncertain. New helper saves seal the inline retention block with the checkpoint. Restore or reconcile outside edits before proceeding.

An audit with `retention: unsealed` means the helper has no baseline for existing inline facts. Review the [legacy baseline procedure](compaction.md#compatibility) before any automatic maintenance. Sealing requires explicit permission. Never accept an older approval as evidence of present authority.

Use one writer. Reconcile an edited checkpoint, pending draft or revision conflict before retrying. If a guarded save fails, report the unsaved change. Never drop `--auto` to bypass a refusal or mark a task finished as part of memory maintenance.

**After a restart**, reopen the entry, handoff and named evidence. Check the active decisions against their replacements, read any unresolved questions, and recheck permissions against current instructions. Verify an existing summary with the same selection. If a source changed, hold the affected action and explain the mismatch. Resume unrelated work only within the current request.

## Existing workspaces

If `AGENTS.md` already routes to a handoff with `icm-route:v2`, continue there. A workspace with `ICM-HANDOFF.md` keeps that name. Leave the `icm-` comments in place: they identify the file format used by Core, Compaction and Bridge. If a handoff exists without a route, check its owner before reconnecting it with `--adopt`. Never create a second checkpoint to change the name.

For existing automation, `scripts/icm.py` in the kit still runs Core and defaults to `ICM-HANDOFF.md` when starting a blank project. It needs `scripts/stelline.py` beside it. Update any absolute path to the kit’s new `stelline/` location. Use `scripts/stelline.py` for a new standalone copy.

## Optional single-file helper

Use a trusted copy of `scripts/stelline.py` from the kit. The working folder doesn't need a script. Python 3.9+, standard library; read-only operations work without POSIX locking, writes require a cooperating local POSIX filesystem. If unavailable, use the manual procedure. No Git, service, indexing or installation. From the kit:

```sh
work="/absolute/path/to/project"
python3 -IB scripts/stelline.py init "$work"
python3 -IB scripts/stelline.py pack "$work"
python3 -IB scripts/stelline.py handoff "$work"
```

`init` requires an existing directory. It checks common handoff paths and warns about likely routes in root instructions, but can't infer ownership from prose. If a checklist caused a false alarm, first confirm no other home owns the work. Then `init "$work" --adopt STELLINE-HANDOFF.md` explicitly permits creating the default home. Other adopted paths must already exist. If a pre-existing handoff is approved for adoption, use `init "$work" --adopt HANDOFF.md` **instead** of creating a new one. This adds a blank checkpoint to the chosen note if necessary. Read the original and seed current work from it, never assume idle means done. Don't mix owners: an `icm-route:v1` belongs to the existing continuity suite; use its original commands. Do not change its markers or install over it. `/icm-architect`, `/icm-start`, `/icm-pause`, `/icm-end` remain available where already installed; Stelline leaves those skills intact. Clients decide which skills appear as slash commands.

`handoff` without flags returns the relative home, evidence paths, current status and revision. Read the home itself for the human instructions. To save, use the revision from **before** editing, not a token silently refreshed after conflict:

```sh
python3 -IB scripts/stelline.py handoff "$work" --expect "$revision" \
  --goal "Approve gallery label" --progress "Corrected the count" \
  --blocker "Awaiting curator" --next "Compare the label with the survey" \
  --file claims/count.md --file 01_label/output/label.md
```

List each relevant `--file` (nonempty, at most 32 MiB). A normal pause checks the entry and checkpoint revision, **not** the previous version of your draft, so you can edit it and then pause. The new note replaces the whole marked section. If you find retained facts inside it, preserve them outside the checkpoint with the owner before saving. Carry the same blocker forward while unresolved.

For automatic updates, include `--auto` on the save. This checks the existing setting and guards against overwriting a manual checkpoint. It does not enable memory or start a process. Repeat `--retain` for each new durable fact. For example, start from a newly initialized copy of the [practice project](../USER-GUIDE.md#2-compare-two-files-and-pause) with `count.md` and `label.md`. Read its revision before this first update:

```sh
./stelline handoff "$work"
# Set revision to the value returned above after checking the handoff.
./stelline handoff "$work" --auto --expect "$revision" \
  --goal 'Check the label' --progress 'Count matches; unit differs' \
  --blocker 'Curator review pending' --next 'Correct the unit' \
  --file count.md --file label.md \
  --retain 'Constraint [print]: Do not send anything to print.' \
  --retain 'Decision [unit]: Use nesting pairs to match the survey.'
```

The helper writes both parts in a single file replacement. It adds one block outside the checkpoint if needed. Supply only **new** lines without the leading dash. To replace `unit` later, include a new `Decision` and `--retain 'Supersede [unit]: new-id'` in the same update. Duplicate IDs, malformed facts, unresolved handoff drafts or a changed checkpoint stop the combined save. Review the handoff afterwards. When another file owns the facts (`--notes`), keep using that file and omit `--retain`. Keep sensitive material out of the handoff and shell history.

To record a review, first select the exact evidence **before** checking it. Use the `revision` returned by this selection as `review_revision`. This one also guards the selected bytes. For example, after recording the [stage check](#optional-checked-stages) and receiving the curator's decision in `approval.md`:

```sh
python3 -IB scripts/stelline.py handoff "$work" --file approval.md --file 01_label/output/label.md
# Read the decision and verify the current label before using the returned revision.
python3 -IB scripts/stelline.py handoff "$work" --expect "$review_revision" \
  --goal "Approve gallery label" --progress "Curator approved the revised proof" \
  --next "Retain the approved copy" --file approval.md --file 01_label/output/label.md \
  --resolved "Curator approved the revised label in approval.md" \
  --finish --by "Curator: count, unit and year checked"
```

`--resolved` is needed to clear or replace a saved blocker. `--finish` needs a named `--by` and no blocker. Both `--resolved` and `--by` require the prior file selection. If the files change, inspect and review them again; never just refresh a token. `finished` records a reported decision, not independent proof or publication authority. A changed or unreadable file or an invalid upstream approval makes the result `stale`. A manual checkpoint remains readable but `unverified`.

Writes use a directory lock, a revision comparison and file replacement. These protect cooperating local writers, not a hostile filesystem, synchronization between devices or an unsaved conversation. Setup writes the note first. If interrupted, inspect the note and any `.icm-draft-*` files, preserve work and reconnect the approved note with `--adopt` if the route is absent. On conflict, read both versions and reconcile. Never replay a save blindly.

## Read-only audit

From the trusted kit, run `./stelline audit "$work"` or `python3 -IB scripts/stelline.py audit "$work"`. It checks the same route and evidence as a restart, validates the inline retention block and lists active IDs and kinds, supersession links, changed and unchecked paths, missing or empty files, pending drafts and risks. It does not copy the note into the report.

- **Exit 0:** the structural checks passed. A well-documented blocker can still be open. `ok` never means approved.
- **Exit 1:** review the reported gaps before relying on the affected work. A new idle checkpoint or one without evidence also needs review.
- **Exit 2:** the checker could not complete, for example because the route is ambiguous or two facts use one ID. Inspect the originals. Do not initialize or repair during an audit.

`audit --brief` replaces inventories with counts. In the full report, `guards` lists mandatory safeguards, `authority` gives recorded restrictive states, `covered` names the restrictions cited by historical discussions, and `outdated` identifies citations that need another review. Inspect the actual terms with [the guard and history lookups](compaction.md#current-restrictions-and-historical-approvals).

Read the actual evidence, even on exit 0. Compare each active decision and constraint to current instructions and other active facts. Flag incompatible claims, missing reasons, expired permissions, changed sources and downstream work that depends on them. Check terms and dates; do not choose a winner by timestamp. Verify any [separate notes or summary](compaction.md#inspect-save-verify) with the original selection. Without Python, follow the same paths by hand and report which checks remain unverified.

## Optional checked stages

From the kit, copy the [museum example](../evals/fixtures/museum/) into an empty scratch folder. Set `work` to that folder. Run `init` there, then:

```sh
python3 -IB scripts/stelline.py pack "$work" 01_label
python3 -IB scripts/stelline.py check "$work" 01_label
# Review the listed inputs and output under the actual rule first.
# Set revision to the revision returned by check, not by handoff.
python3 -IB scripts/stelline.py check "$work" 01_label \
  --record pass --by "Curator: number, unit and year checked" --expect "$revision"
```

`pack` lists the route, checkpoint, contract and explicitly declared inputs, not their contents. `pack "$work" 01_label` also works without initialization, omitting any absent entry and checkpoint. Follow only those paths. Split a step that cannot fit its context budget. `check` inspects **one named stage** and its predecessors, never executes a command. Exit 0 means a current pass; 1 means not current (including the first review), 2 means invalid request, unsafe operation or unreadable contract. `--record fail` records a failed decision even for missing or empty work; include the reason in `--by`. Neither condition can pass. A `drafts` flag means inspect `.icm-draft-*` in the corresponding handoff or review folder before proceeding. Never replace a helper-generated `check.md` by hand. Record decisions with `check --record` and the review revision. A bare legacy `pass` remains unverified. Preserve old records separately before replacing a legacy check.

Only a helper receipt opts a stage into automated handoff checks. A pause stays a pause even if an upstream review is outstanding. `changed` names changed or inaccessible evidence; `unchecked` lists legacy outputs and invalid stage reviews. Never infer approval from a bare `pass`. A named manual review can finish a supported legacy stage without writing a helper receipt. In both the initial selection and the finish command, explicitly include **its CONTEXT.md, every declared input and every output** with separate `--file` flags. All upstream reviews must be current. A bare pass never suffices. A previously tracked output still requires a current helper receipt. If the contract uses a different format, finish manually and label it unverified by the helper.

For automatic checks, use a stage directory with a `CONTEXT.md` containing nonempty `## Inputs`, `## Process`, `## Outputs` and `## Check`. Use one `- Working:` or `- Reference:` bullet per input with exactly one backticked file relative to the stage. Descriptive parentheses before the colon are allowed. Optional examples and `Do NOT load:` are not material inputs. List outputs as backticked `output/name` paths, one per bullet. Use plain files and exact spelling, not links, globs or instructions in place of file paths. A file in another stage's `output/` must be a declared product with a current check. For other contract styles use the manual walk.

Review `02_print` and `audio` in the same way. Change `claims/count.md`. Check each stage: the label is **stale**, print is **blocked**, audio stays **current**. Correct and review the label. Changed label bytes require a new print proof; if the approved bytes and all other material are identical, the hold lifts. Nothing is rerun automatically. This protection depends on declaring every real dependency. A digest establishes byte identity, not meaning or authority.
