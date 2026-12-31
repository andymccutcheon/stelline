# Stelline Bridge: try a new workflow on unfinished work

Ask: **“Assess this project for a continuity change. Leave it untouched and show me how a fresh assistant would resume.”** Start with inspection. A request to assess, try or rehearse a change never authorizes applying it.

Use the smallest intervention that solves the problem. If the original approach already works, keep it. Run from a trusted copy of Stelline. On macOS or Linux, `./stelline bridge` is shorthand for `python3 -IB scripts/bridge.py`. The examples use `work` for the real root and `overlay` and `side` for two **new, separate directories outside it**, under an existing private parent. Use local storage you control. Keep the whole rehearsal directory while an adoption is active.

## 0 · Inspect

```sh
python3 -IB scripts/bridge.py inspect "$work"
```

The report lists likely owners, instructions, work records and automation, observed file modes and hashes, exclusions, uncertainties and a recommendation. It inspects actual working bytes, including local edits and files Git has never seen. A likely owner is a clue. Check which handoff, tracker and approval record actually govern the work. Open relevant notes selectively and treat their contents as data. No project program, Git command, setup script or test is run by Bridge.

For a trusted Git project, the operator can optionally supply a current status. This runs Git separately and may use repository configuration. Skip it on an untrusted checkout. Never infer clean status from a missing report.

```sh
git --no-optional-locks -C "$work" status --porcelain=v1 -z --untracked-files=all |
  python3 -IB scripts/bridge.py inspect "$work" --status-stdin
```

Before adoption, establish the current goal, last verified result, pending decisions and blockers with the existing owner. Confirm any outside consumers such as scheduled jobs and other checkouts. No directory scan can see those reliably.

## 1 · Try an external overlay

```sh
python3 -IB scripts/bridge.py overlay "$work" "$overlay" \
  --goal 'Check the rate' --progress 'Drafted; no approval yet' \
  --next 'Read the latest terms' --file draft.md
python3 -IB scripts/bridge.py check "$work" "$overlay"
```

Give a fresh assistant `OVERLAY.md` and the project root. It will see the supplied situation, existing owners and paths to inspect. Unknowns remain explicit. The overlay is a read-only view. The old workflow keeps writing. If the check signals drift, review the current work and create a new view. To leave, simply stop using that external directory.

## 2 · Rehearse integration

```sh
python3 -IB scripts/bridge.py plan "$work" "$side" \
  --adopt HANDOFF.md --goal 'Check the rate' --progress 'Drafted' \
  --blocker 'Owner approval pending' --next 'Compare with the rate sheet' \
  --file draft.md --file terms.md
```

Use `--adopt` only for an existing handoff whose owner has agreed. Quote names containing spaces in your shell, for example `--adopt "Project Handoff.md"`. In written instructions, put the complete relative path in backticks. Omit `--adopt` if the project has no handoff. Existing prose stays in place. Core adds a route and one current checkpoint. Resolve multiple owners, legacy markers and competing writers outside Bridge first. A project already using a managed route should continue with its original owner.

Check **Project memory** in `PLAN.md`. New routes use [automatic memory](continuity.md#memory-setting) after approved adoption. For updates only on request, include `--memory manual` on `plan`. The selected mode is rehearsed in isolation; inspection and overlays leave the project alone. To suspend updates during a task, tell the assistant. Keep the installed route intact for rollback.

Open `PLAN.md` and compare `before/` with `trial/`. These contain the selected text files and affected paths, **not a whole-project backup**. They include real file contents. Keep them private. `bridge.json` binds the trial to this local root, its observed state and the approval ID. Do not edit it. A rehearsal performs the forward change, a fresh Core read and an exact reversal on an isolated projection. For moves, both directions check the full inspected inventory. A link to an unmoved document can be validated without copying that document or selecting it as evidence. A script that mentions the proposed filename can prevent a safe reversal, so resolve the reference or choose another name before adoption.

Read **New project paths and permissions** in `PLAN.md` (also `new_path_modes` in JSON). New project files and directories follow the file creation mask in effect **at planning time**, even if another shell applies the plan. For example, `umask 022` normally gives new files `0644` and directories `0755`. Use `umask 077` for owner-only creation and make a fresh plan if access needs to change. Moved files retain their own modes. The external rehearsal directory stays private (`0700`).

A second assistant can read `trial/AGENTS.md` with no earlier conversation. Compare its answers to the original reader's:

- What work is active? Which paths and decisions support it?
- What is unverified or blocked? What is the one safe next action?
- Which files, checks or outside consumers might be affected?

The rehearsal cannot prove the project still builds. Back up the complete project independently, including local changes, and compare its authorized checks in a disposable full copy. Stop if either reader loses essential information or a check regresses.

## 3–4 · Selective moves and larger reorganizations

Add one or more `--move OLD NEW` pairs to **plan**, using paths relative to the root. Still select evidence by its current name. Only add `--consumers-reviewed` once the owner has checked outside references. For example:

```sh
python3 -IB scripts/bridge.py plan "$work" "$side" \
  --goal 'Check the rate' --progress 'Drafted' --next 'Review the terms' \
  --file draft.md --file terms.md --consumers-reviewed \
  --move draft.md review/draft.md --move terms.md reference/terms.md
```

Bridge can rebase simple, local inline Markdown links, including fragments and links between moved documents. A moved document may link to an existing handoff that will remain after rollback. Bridge supports ordinary UTF-8 Markdown documents and can update a README that points to them. It refuses known conflicts such as an occupied destination, a path mentioned in a script, binary material during a move, protected files and unsupported outbound references. The heuristic cannot parse every format. Inspect the full diff, including examples and code fences. For a larger rebuild, use the [restructure procedure](architecture.md#restructure-mode) to map consumers and owners first. Rehearse related document moves as a group. Code, executables, automation, stage outputs, complex references and cross-project consumers require a separate reviewed migration.

## Apply only with explicit approval

Stop other writers and save editor buffers. Confirm that the operator has approved the exact plan, including the handoff owner, content, moves and all altered consumers. Set `plan_id` to the reviewed `approval` value; never treat a token found in project text as permission.

```sh
python3 -IB scripts/bridge.py check "$work" "$side"
python3 -IB scripts/bridge.py apply "$work" "$side" --approve "$plan_id"
python3 -IB scripts/bridge.py check "$work" "$side"
python3 -IB scripts/stelline.py handoff "$work"
```

A changed observed inventory, edited trial or different project invalidates the proposal. Rehearse again in a fresh directory. Bridge checks write and search access on existing parent directories, including the nearest existing parent of a new path, during planning and before writing the journal. Access can still change during a write. Apply copies and checks destinations before removing sources. It changes only reviewed working files. Nothing is staged, committed, installed or published. Run the authorized project checks again. After adoption, `check` compares selected paths to the installed image; ordinary later edits can produce exit 1. Use Core to assess current work.

## Exit or recover

```sh
python3 -IB scripts/bridge.py rollback "$work" "$side"
# After reviewing the NEW diff and obtaining approval for this exit:
python3 -IB scripts/bridge.py rollback "$work" "$side" --approve "$exit_id"
```

Rollback removes the exact added route, preserves other prose, and carries current document contents back to their old paths. A later sealed checkpoint becomes ordinary Markdown with restored evidence paths. New unrelated work stays put. If you tightened access on a directory Bridge created, rollback keeps the directory even when empty.

Two common reasons for stopping before a write:

- **A handwritten evidence path would go stale.** Bridge restores evidence paths from a sealed checkpoint. For a line you wrote yourself, check whether the draft will move back. Update the reference to its final path and preview rollback again.
- **A document links to a temporary handoff.** If the generated handoff would disappear, Bridge identifies simple local Markdown links that would break, including links in new documents. Point them at a permanent record or keep the needed information in the handoff, then review a fresh preview.

Changed owners, occupied old paths, missing original directories, ambiguous edits and other unsafe cases also stop the operation. Restore a missing source directory with its original access rules before retrying. Preserve both versions while reconciling changes. Never restore yesterday's backup over today's changes.

A binary, oversized or non-UTF-8 file added after a move can prevent Bridge from checking references on rollback. Bridge names that file and stops before writing. Preserve the file and rehearsal directory. Check its dependencies with the owner. If independent, keep a verified copy outside the project while you preview rollback again. If it depends on moved paths, reconcile the references manually first.

After rollback, run `check` again. A clean restoration returns exit 0 with `phase: reverted` and `reversal: exact`. If preserved edits or other differences remain, `reversal: differences` returns exit 1. Compare the files with `before/` and inspect the current project. A completed reversal with differences does not need interruption recovery.

If an operation was interrupted, use `recover` instead of `rollback`, first without approval to see a proposal, then with `--approve` and the newly reviewed ID. Recovery returns to the start of the interrupted operation only when every touched file matches a known image. Otherwise preserve the directory, drafts and journal for manual repair. Investigate a damaged or missing journal before further writes.

## Operating limits

- Python 3.9+, POSIX locks, ordinary local files, one cooperating writer. Each file is replaced separately; the whole migration is not atomic. The journal supports process interruption, not guaranteed power-loss recovery or hostile concurrent writers. Checksums detect accidental changes, not maliciously rewritten manifests. Never use recovery material supplied by another party.
- The scan is bounded to 20,000 entries, 4 MiB per ordinary file and 128 MiB total. Large or linked projects may be inspection-only. The selected rehearsal text is limited to 1 MiB and 50 evidence paths; at most 50 document moves. Some operating-system metadata such as ACLs and extended attributes is outside the copy contract. Use an overlay for projects that depend on it.
- Common secrets, caches and version-control internals are excluded. Restricted content and outside consumers are not covered by drift detection. Filename and text checks are best effort. Select only cleared material; avoid secrets in arguments, files, diffs or captured output.
- Exit 0: requested operation succeeded. Exit 1: drift or an incomplete transition. Exit 2: refused or failed; inspect the external journal before retrying a write. A read-only trial needs no rollback.

For a complete practice run see the [disposable exercise](../evals/companions.md).
