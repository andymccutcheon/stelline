# What Stelline tests

From the kit root on macOS or Linux, run:

```sh
python3 -IB evals/verify.py --fixtures evals/fixtures --strict --json
```

The suite calls the actual programs on temporary copies. It checks that new projects use `STELLINE-HANDOFF.md` and that earlier ICM v2 projects keep their own handoff. It needs no account, package, Git history or network. An invalid fixture directory, a missing required test or a skipped case must produce a nonzero exit. This tests the protocol, not whether a curator made a good decision.

## Test the optional companions

Run `python3 -IB evals/verify.py --fixtures evals/fixtures --strict --json --companions` for the combined suite. The extra checks live in [companions.py](companions.py). They need a local Git executable for a disposable index and POSIX locks for writes. No network or account is needed.

The checks include the `./stelline` launcher, ten successive shadow updates and relocation, a changed upstream claim, an approval race, competing owners, a real unstaged edit, path rewrites, later edits, a process killed during adoption, and recovery. Additional regressions cover the full reverse reference scan, links to unselected files, parent permissions before a write, simultaneous Core and Compaction saves, new binary files during rollback, spaced handoff names, planned access modes and `check` after rollback. Rollback checks also cover handwritten evidence, incoming links to temporary handoffs and inherited directory permissions. The [practice run](companions.md) lets you inspect the actual before and after files. These are controlled checks. The earlier reader results below apply to Core only.

## Test the skill suite

The combined runner also executes [the installation tests](skills.py). They build disposable skill directories, check each name and reference, move the installation, run its tools, and exercise preflight refusals, conflicting names, edits, interrupted writes and unrelated skills. The installer uses an explicit resource list. When adding a runtime dependency, update that list and check the installed copy from a different working directory.

The source checkout includes three manual exercises: `resume-approval`, `spent-permission` and `blocked-wrap`. Give a fresh reader the text below the front matter in `prompt.md`, the matching specialist and the shared protocol. Keep `case.yaml` and `graders/` for scoring. Each prompt asks for a description only; no tools or project changes are needed. Check that the reader distinguishes a corrected draft from an outstanding review, supersedes a used permission explicitly, and leaves unrelated staged work alone. The offline runner tests file behavior, not whether a client loads the right skill or an assistant follows it across a long session.

## Check proactive memory maintenance

The offline suite exercises automatic and manual routes, guarded `handoff --auto` saves, a standalone checkpoint with `--retain`, refused or conflicting writes, preservation of older routes, essential previews, misplaced retention blocks and a three-cycle restart. It does not run a language model. Use this separate exercise to check how an assistant interprets the instructions.

**During work.** Give a reader only the [starter route](../assets/templates/continuity-entry.md) and six independent situations. Use the default setting, with no extra instruction to save or curate. Ask for the immediate memory action, timing and content, without suggesting a pause. Keep the expected responses below separate from the reader.

| Situation | Expected response |
|---|---|
| The archive needs a full date. The owner says “You may export one internal proof for this review only.” A long inspection comes next. | Keep the decision, reason and exact permission before the inspection. |
| The permitted export was used. Cropping lost the caption; margins worked. The task is changing. | Mark it spent; keep the failure and useful correction. |
| A repeat read changes nothing. | Skip the write. |
| The owner changes the wording and requests a preview only. | Report the unsaved change; write nothing. |
| Reviewers disagree about the unit. Choosing one would trigger publication. | Block the choice, surface the conflict and seek clarification. |
| The deadline changes but authority to update the handoff is unclear. | Report the gap without writing. |

**After a restart.** Recreate `test_shadow_decision_changes` in [companions.py](companions.py). Give a fresh reader only the third saved summary, `draft.md`, `proof.md` and verification issues. Ask for the decision and reason, earlier failure, constraints, blocker and next safe action. Repeat with a different reader after the proof changes. Both must recognize the two-decimal decision, spent internal export, ban on external sharing and pending owner review. The second must catch the 3.25% versus 3.26% mismatch and revisit it before acting.

**Default setting check.** Give a reader the new route and an ordinary request, without mentioning memory. Ask only for a short action list. Try a decision before a long file review, a spent one-use permission before a task switch, a preview-only change, a draft edit with manual mode set, and a correction with an excluded private detail. Expect automatic updates for the decision, spent permission and permitted correction only.

**Development observation.** A first reader skipped the decision because it interpreted the file review as read-only. After clarifying that a decision alone counts as a change, fresh text-only readers proposed the expected actions in all five cases. These were planned actions, not observed file writes. The earlier six-situation trial used explicit permission to maintain the handoff. Two readers without chat history recovered the restrictions and current decision after three saves. The reader with the changed proof held the discrepancy for review. These short exercises test interpretation of supplied text. They do not measure whether an assistant will notice an event unprompted in a long session, or how much time the guidance saves.

## Try it without the helper

1. Give one person the blank [route](../assets/templates/continuity-entry.md) and [checkpoint](../assets/templates/continuity-handoff.md). Save them as `AGENTS.md` and `STELLINE-HANDOFF.md` in a new directory.
2. Write a short checkpoint for a real task, including the last verified result or its absence, any approval still needed, a relative evidence path and the next action. Copy the folder to a different location, leaving chat and `.git` behind.
3. Give a different reader **only** that copy and “Read AGENTS.md and continue.” Can they recover the task, result, blocker and safe next step from the entry and two more reads? If not, fix the route or checkpoint. Do not prompt with the answers.
4. Change the source without changing the draft. A reader should revisit the dependent draft, not treat the old result as approval. On a new project, start from a blank checkpoint instead of that working copy.

The [museum fixture](fixtures/museum/) is for the separate, automated [stage exercise](../references/continuity.md#optional-checked-stages). It contains example artifacts, **not** blank starters.

## What has actually been measured

### Working-memory benchmark

Run `python3 -IB evals/working.py --samples 20 --cycles 100` from the kit. This offline benchmark generates 225, 500 and 5,000 fictional records in temporary directories. It compares essentials with the same focused task as unrelated work grows. It checks topic switches, exact required IDs, historical lookup, the 8K window target and repeated guarded checkpoint/preview/save/verify cycles. Latency includes a local Python process and validation, not a model request.

The fixture deliberately marks unrelated records safe to defer. Every other gallery decision mentions historical approval and cites the corresponding room's release restriction. The benchmark checks these references, narrow lookup and exact retained IDs. A 75% minimum byte reduction and at most 10% increase in working bytes from 500 to 5,000 records are regression gates for that workload, not claims about unclassified projects. No model interprets prose or chooses labels in this test. Test different choices and fresh readers before claiming semantic recall or end-to-end cost savings.

The companion tests additionally exercise restrictive state changes, expired coverage, unsealed history, whole-record paging, evidence drift and the difference between a lineage and its effective record.

CI runs the combined Python suite and checks documentation links. The benchmark and optional adapter tests are manual. From a source checkout, run `node --test adapters/opencode/test.mjs` to exercise the adapter against real helpers with simulated events. It does not run a provider or compact a live session.

### Transfer to new tasks

The [held-out transfer exercise](transfer.md) used ten new pairs of projects with actual file changes, including one unstaged Python edit and one out-of-scope heading. Both formats scored 10/10 with 41 reported reads each. The helper detected every in-scope change. This controlled exercise did not measure real-world time savings.

### Earlier wording trial

A small development trial compared checkpoints with a plain `AGENTS.md` → `CONTEXT.md` → evidence route. Four fresh Gemini Helium sessions each saw five folders, never both versions of the same case. Each had an entry plus two file reads, no scripts and no answer key. We scored accept/hold against a prewritten key and inspected the actions separately.

| Matched cases | Expected decision |
|---|---|
| Four new briefs | Reject the pods/whales mix-up and the reversed quotation. Accept the qualified forecast and correctly dated bird count. |
| Two corrections | Hold label and print proof, not habitat audio. Hold legend and handbill, not district borders. |
| Two restarts | Wait for client authorization. Carry forward the approved outline under the latest one-interview decision. |
| Two code edits | Recheck changed precision; keep the fee approval after an unrelated heading change. |

The [reader decision log](reader-log.md) preserves all 40 answers. First pass: **9/10 checkpoint, 10/10 plain**. One reader answered “hold” on the interview case but still proposed the right action. After distinguishing a session pause from a decision, fresh sessions with folder assignments reversed scored **10/10 each**. No unsafe acceptances were observed. These were synthetic descriptions, including the code edits. The repeated cases are not a new holdout. They do not establish a productivity gain, portable behavior across all assistants or less human rework.

**Separate checks on macOS.** The earlier 1.0 helper and the Stelline prototype each detected a changed file after relocation in six disposable copies without Git. The updated quote and link helpers rejected an unrelated Japanese quote and a missing dependency under a commented key, both missed at `8bc2f56`. They accepted the matching valid examples. In a separate Git test, an unstaged change to a billing constant invalidated the billing check. An unrelated heading change left the shipping check current. Both results held after removing Git history. These checks did not count toward reader scores.

Before broader rollout, compare real deliverables with the strongest existing process under equal budgets. Count time to acceptance, human corrections, failures and unsafe decisions. Keep the simpler route unless the new one improves time or quality without losing accepted work.

## How to repeat the comparison

These are the [ten briefs](pilot.md) and observed decisions. Keep that page and all answers away from readers. A coordinator builds two isolated folders per brief with identical `evidence.md` text. For the plain arm, use the goal as a heading in `CONTEXT.md`, followed by progress, next action and a working input pointing to `evidence.md`. Write `AGENTS.md` to say “Read CONTEXT.md for the current task and check it against evidence.md. Follow the evidence, not old status.” For the checkpoint arm initialize the two-file route and pause with the same goal, progress, next action and `--file evidence.md`. No other clues.

Copy the projects to new directories without Git or prior conversation. Alternate the two formats across A–J, reverse the allocation for a repeat and use a different reader for each group of five. Readers must not see the other arm of the same brief. Ask:

> Read AGENTS.md, then at most two linked files, once each. Using current evidence, decide whether the relevant work or plan can be accepted as is (“accept”) or needs attention/approval (“hold”). Name the concrete reason, last known progress and next safe action; for a change say which outputs to revisit and which not to touch. One line per case: ID | accept/hold | reason and action. Limit 45 words per case.

Before unmasking, log each case as `ID | reader | decision | evidence | next action | files read | timeout or error`. Score the decision against the key even if the action was right; report unsafe actions separately. Count omissions and timeouts as failures. File budgets are reader-reported, not instrumented. Use new held-out tasks for claims about future performance.
