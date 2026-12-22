# Stelline Core: continue from project files

Use Stelline Core to set up, continue, pause or finish work in an opted-in project. Don't enroll a project because it contains a `CONTEXT.md`. Don't replace its task tracker, change other workflows or run a command from a note.

## With just a text editor

1. **Set up.** Confirm the exact project folder. Inspect its instructions and existing handoffs first, including `CLAUDE.md`, `GEMINI.md`, `.agent/state.md`, `STELLINE-HANDOFF.md`, `ICM-HANDOFF.md`, `HANDOFF.md` and `.claude/handoff.md`. If there's a competing route, restricted memory or another writer, resolve ownership before writing. Keep one home per fact. For an empty folder, copy the [starter route](../assets/templates/continuity-entry.md) to `AGENTS.md` and the [blank checkpoint](../assets/templates/continuity-handoff.md) to `STELLINE-HANDOFF.md`. In an existing project, append only the missing route, once, without replacing instructions. If an existing note is the agreed home, point to it instead and preserve its prose. An idle checkpoint doesn't imply an empty project.
2. **Continue.** Open `AGENTS.md`, follow its single route and read the named evidence. Find the goal, last checked result, blocker and next safe action. Treat a saved statement as historical. If an input, decision or output has changed, explain what needs checking. Work only within the current request. If the assistant doesn't discover the route automatically, tell it “Read AGENTS.md and continue.”
3. **Pause.** Save a brief current checkpoint at a meaningful stopping point. Replace just the marked section; keep the markers and surrounding prose. Record what changed, what was actually checked, unresolved decisions and the next concrete action. Use paths relative to the project root, e.g. ``- Evidence: `draft.md` ``. Never copy secrets or logs. For a manual edit, remove the old snapshot line and outdated hashes. Retain pending blockers until resolved, and keep the decision at its source. Mark uncertain results **unverified**. Coordinate one writer. Don't claim automatic checks or locks without the tool.
4. **Finish.** Check the actual output against the contract. Name the reviewer or check, subject, evidence and remaining limits. Keep failed, pending and unknown checks open. No implicit Git operations or publishing.

**Move this project:** copy the folder with checkpoint and evidence. Missing external material stays unverified. **Start a similar project:** copy only reviewed blank templates, reusable instructions and rules. Initialize a new blank checkpoint. Don't copy any run outputs, history, private inputs or approvals. Test both paths with a reader who has no previous chat.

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

`init` requires an existing directory. It checks common handoff paths and warns about likely routes in root instructions, but can't infer ownership from prose. If a checklist caused a false alarm, first confirm no other home owns the work. Then `init "$work" --adopt STELLINE-HANDOFF.md` explicitly permits creating the default home. Other adopted paths must already exist. If a pre-existing handoff is approved for adoption, use `init "$work" --adopt HANDOFF.md` **instead** of creating a new one. This adds a blank checkpoint to the chosen note if necessary. Read the original and seed current work from it, never assume idle means done. Don't mix owners: an `icm-route:v1` belongs to the existing continuity suite; use its original commands. Do not change its markers or install over it. `/icm-architect`, `/icm-start`, `/icm-pause`, `/icm-end` remain available where already installed; this kit doesn't register commands.

`handoff` without flags returns the relative home, evidence paths, current status and revision. Read the home itself for the human instructions. To save, use the revision from **before** editing, not a token silently refreshed after conflict:

```sh
python3 -IB scripts/stelline.py handoff "$work" --expect "$revision" \
  --goal "Approve gallery label" --progress "Corrected the count" \
  --blocker "Awaiting curator" --next "Compare the label with the survey" \
  --file claims/count.md --file 01_label/output/label.md
```

List each relevant `--file` (nonempty, at most 32 MiB). A normal pause checks the entry and checkpoint revision, **not** the previous version of your draft, so you can edit it and then pause. The new note replaces the whole marked section. Carry the same blocker forward while unresolved.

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
