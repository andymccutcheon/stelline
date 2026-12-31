# Stelline user guide

You close a chat halfway through checking a museum label. Tomorrow, you open a new chat and ask:

> Read `AGENTS.md` and continue. Before editing anything, tell me what needs attention and why.

A useful answer sounds like this:

> The draft says “38,400 birds.” The source says “38,400 nesting pairs.” The year and number match, but the unit changes the meaning. Correct the label, then ask the curator to review it. Printing is still on hold.

This guide shows you how to get that answer from the project files alone.

## Where to start

Stelline uses **Interpretable Context Methodology (ICM)**. You leave enough information in ordinary text files for someone else to pick up the work.

| What you want to do | Start here |
|---|---|
| Install the suite or find a shortcut | [Choose a skill](#choose-a-skill) |
| Pick up a task in a new chat | [Use Stelline Core](#use-stelline-core) |
| Try Stelline on a project already in progress | [Start with Bridge](#start-with-bridge) |
| Keep decisions current between pauses | [Maintain the handoff during work](#keep-memory-current-as-you-work) |
| See what a shorter summary would keep | [Preview compaction](#preview-compaction) |
| Repeat a process or organize a collection | [Build a repeatable workflow](#build-a-repeatable-workflow) |

**Keep the kit and your project separate.** The `stelline` folder contains this guide, [SKILL.md](SKILL.md) and the tools. Your project folder holds your work. Give your assistant access to both and tell it which folder to work in. You can use the kit without installing it.

You can paste the prompts below into a chat or manage the files yourself in a text editor. The [optional Python tools](references/continuity.md#optional-single-file-helper) can flag changed files and conflicting saves.

## Choose a skill

Start with **Stelline** if you’re unsure. Say what you want to do. On clients that support skill shortcuts, you can also use the names below directly. A slash is shorthand in this guide; some clients use a picker, a different prefix or plain language.

| Skill | Example request |
| --- | --- |
| `/stelline` | “Help me choose how to continue this project.” |
| `/stelline-init` | “Set up project memory in this new folder.” |
| `/stelline-start` | “What changed since yesterday? Give me the next safe step.” |
| `/stelline-memory` | “Remember why we switched to nesting pairs.” |
| `/stelline-pause` | “Save where we are and stop. Leave Git alone.” |
| `/stelline-compact` | “Preview what the next chat will see, including what you left out.” |
| `/stelline-bridge` | “Show me how this existing project could use Stelline. Inspect only.” |
| `/stelline-audit` | “Which decisions conflict, and which files have changed? No edits.” |
| `/stelline-wrap` | “Check the work and close the session. Keep pending approvals open.” |
| `/stelline-architect` | “Organize our recurring exhibit reviews into stages.” |

For everyday work, set up a new project once. Start the next chat in the same folder. If your assistant doesn't read the project instructions automatically, ask it to read `AGENTS.md`. Recording decisions is automatic by default when the assistant follows the instructions. You can correct or pause memory without learning any commands.

**Pause or wrap?** Pause saves your place. Wrap also checks whether the work is ready to finish. Unresolved work stays open. Neither authorizes a commit or push. The [audit](references/continuity.md#read-only-audit) checks saved evidence without changing it. The assistant still needs to read the evidence and judge whether the claims agree.

## Install the suite

Skip installation if you want to use the [two-chat exercise](#use-stelline-core) directly. A client that accepts only one skill, or isolates each skill from its neighbors, can use the complete `stelline` folder with its single `SKILL.md`. The main skill opens the same [specialist instructions](skills/README.md) as the shortcuts. Keep `skills/` with the kit.

For a client that reads sibling skill folders, use macOS or Linux with Python 3.9 or newer. Run from the trusted source folder, separate from the destination. Choose the **directory that holds skills**, without adding `stelline` to the end. The example uses `~/.agents/skills`; use [your client’s location](README.md#optional-skill-installation) if different. Its parent must already exist. Use a direct path without symlinks.

```sh
./stelline skills list
skills="$HOME/.agents/skills"
./stelline skills install "$skills" --dry-run
```

Review the ten names. The preview checks the destination and writes nothing. When ready:

```sh
./stelline skills install "$skills"
./stelline skills verify "$skills"
```

The installer creates `stelline` with the shared tools, references and templates, plus nine `stelline-*` siblings. It copies only the [listed resources](scripts/skills.py) and the MIT license. Keep those ten folders together. It leaves other skills, including ICM, alone. Installation doesn't initialize any project, register host commands, install hooks, watch chats or start a new session.

**Check discovery.** Refresh your client's skill list or open a fresh chat. Ask for Stelline by name in a disposable folder, then try a read-only audit. Run `verify` from a separate trusted copy so it can detect changes to the installed kit itself. Only the client can confirm discovery. If it cannot read sibling resources, use the main skill.

**Existing copy or interrupted install?** An identical installation returns `unchanged`. A partial suite, an extra or edited file inside a managed folder, or a name collision stops installation. Inspect the affected folders and preserve customizations. Try a clean destination before switching. To upgrade or remove the suite, move only the Stelline folders you installed to a private backup outside skill discovery. Install a new copy if desired, verify it and try a practice project before retiring the backup. Your project files stay where they are.

## Use Stelline Core

### 1. Set up a practice project

Create an empty folder called `Tern exhibit`. With your assistant working in that folder, ask:

> Read `SKILL.md` in the `stelline` folder. Set up Stelline here using the two-file workflow. Show me what you created.

You should see two files:

| File | When you use it |
|---|---|
| `AGENTS.md` | Open this first. It tells the reader where to find the current work. |
| `STELLINE-HANDOFF.md` | Update this at meaningful changes, pauses and completion. The **checkpoint** is the section that describes where you stopped. |

Already have a handoff such as `ICM-HANDOFF.md`? Follow the existing instructions in `AGENTS.md` and [keep the same handoff](references/continuity.md#existing-workspaces).

Doing it by hand? Copy the [starter instructions](assets/templates/continuity-entry.md) and [blank handoff](assets/templates/continuity-handoff.md) into the empty folder under the two names above.

### 2. Compare two files and pause

Add these two plain text files to `Tern exhibit`. The mistake in the draft is intentional.

| File | Contents |
|---|---|
| `count.md` | `2024: 38,400 nesting pairs.` |
| `label.md` | `2024: 38,400 birds.` |

Ask:

> Compare `label.md` with `count.md`. Leave the draft as it is for now. The curator must review the correction. Do not send anything to print.

At this point the assistant should update `STELLINE-HANDOFF.md` on its own. Open it to see what the next chat can recover. The checkpoint should read something like this:

```text
- Goal: Prepare an accurate exhibit label for curator review.
- Progress: Year and number match. The draft says birds; the source counts nesting pairs.
- Blocker: Curator review pending. Do not send anything to print.
- Next: Change “birds” to “nesting pairs” in label.md.
- State: blocked
- Evidence: `count.md`
- Evidence: `label.md`
```

**Evidence** means the files someone can open to check the claim. Their paths start at the project folder. Here, you can correct the wording while approval is pending.

For a manual pause, replace only the text between the checkpoint markers. Preserve the markers and surrounding notes. Remove old file hashes and the snapshot line. The helper will treat the result as unverified. See [manual and automated handoffs](references/continuity.md) for both methods.

### 3. Try a fresh chat

Open a new chat with access to `Tern exhibit` and no earlier conversation. Ask:

> Read `AGENTS.md` and continue. Before editing anything, tell me what needs attention and why.

The reader should find the mismatch, name both files and explain what is waiting on the curator. This is the **walk test**. If the reader guesses, check where `AGENTS.md` points and whether the handoff names the actual evidence. Fix the files and try again.

Then ask:

> Correct the unit in `label.md` and compare the whole line with `count.md`. Keep the curator review open and the printing restriction in place.

The next action should now be to obtain the review. Repeat **Continue** and **Pause here** as often as needed.

### 4. Finish after review

**In the practice folder only**, compare the corrected label with the count. If they match, create `review.md` with this fictional review:

```text
Practice curator approved label.md: 2024: 38,400 nesting pairs.
```

For real work, wait for the actual reviewer's decision. Once you have it, ask:

> Read `review.md`. Check that it covers the current `label.md` and that the year, number and unit match `count.md`. If they do, record who checked what, resolve the blocker and finish the label task. Do not send anything to print.

**Finish** records the result. Sending, publishing and committing each need their own authorization. If the source changes later, reopen the comparison before relying on the old approval.

To **move this project**, take the whole folder, including evidence. To **start a different exhibit**, reuse the blank templates and shared rules. Leave the first exhibit's drafts, decisions and approvals behind.

## Keep memory current as you work

**When you set up Stelline, project memory starts in automatic mode.** Just work normally. Your assistant chooses what a future reader will need and updates the same handoff at natural breaks. You don't have to tag facts, approve each routine update or say “pause.”

For example, say the curator changes the unit to “nesting pairs” and allows **one internal proof for this review only**. The assistant should record why the unit changed and the exact limit on that permission. After the proof is made, it should mark the permission used. Tomorrow's reader should know to ask for review and leave printing on hold.

**You can still curate the record.** These requests are optional:

- “Remember that the count is provisional.” Keep the qualification with the decision.
- “Correction: the curator reviews this, not the printer.” Preserve the correction and mark the old decision as replaced.
- “Leave the venue out of memory.” Exclude it from new updates and summaries. Removing it from existing files or history is a separate task.
- “Show me what you're keeping. Preview only.” Inspect the record without changing any files.

For a single task, say **“Don't update project memory this time.”** For a project that should save only on request, say **“Set up Stelline with manual memory.”** Either mode lets you review the handoff and make corrections. [How to check or change the setting](references/continuity.md#memory-setting).

Automatic updates depend on your assistant reading the instructions and having write access. They cover the project's handoff only. A separate saved summary needs its own authorization. Existing projects keep their current rules, and a host can shorten a chat without warning.

## Preview compaction

Use this when a chat gets long. Imagine you're back at the first pause, before the unit is corrected.

> Show me exactly what would survive compaction. Include the printing restriction word for word. Show what you left out and flag anything missing. Preview only.

Stelline Compaction builds a separate Markdown summary called a **shadow**. Your live chat stays as it is. The tool reads the checkpoint and facts your assistant or you recorded. It cannot discover a rule that exists only in conversation.

**1. Check for gaps.** The assistant should already have kept the printing rule. Here's an example of the block it can maintain outside the checkpoint. You can inspect it or ask for a correction. You don't need to write it yourself.

```text
<!-- icm-retain -->
- Constraint [print]: Do not send anything to print.
- Decision [unit]: Use the unit in the source.
- Context [draft]: The first draft said “birds.”
<!-- /icm-retain -->
```

**2. Choose what stays.** Try asking, “Show me just the essentials.” The [essentials preview](references/compaction.md#choose-what-to-carry) leaves out optional history unless you specifically keep it. The optional `Context` line should disappear from the retained facts. Active constraints, decisions, failures and questions stay. If a decision changes, use `Supersede` to name its replacement.

**3. Optional: save and verify.** Ask the assistant to save the reviewed version to a private file outside the project, then verify it against the current files. Reuse that path for later previews so the tool can flag a lost decision.

A busy writer, a changed source, an unverified manual checkpoint or too little space for required facts can stop the save. Recheck the work or adjust the space limit before trying again. Without the helper, compare your summary with the files by hand and mark it unverified.

[Compaction commands, examples and limits](references/compaction.md)

### Working on one part of a large project

Try “Preview what I need to resume the label work. Show me the audio decisions separately.” The optional **working view** keeps restrictions, protected facts, unclassified decisions, failures and questions, and the topics relevant to the task. Reviewed facts belonging only to other topics stay in the original file.

```sh
./stelline audit "$work" --brief
./stelline compact preview "$work" --working --brief
```

Use the full report without `--brief` to see the reasons for exclusions and any problems. A hold or overflow means the brief contains **no usable summary**. If size is the only issue, `page_cursor` lets the assistant read the same preview in smaller pieces. It must follow every page and check the original files. When evidence changes, start over.

You can also ask “Which restrictions still apply?” or “What replaced our old decision about `unit`?” These lookups still check the evidence. They return only the requested part of the record:

```sh
./stelline compact guards "$work"
./stelline compact history "$work" --id unit --current
```

For the earlier wording as well, use `--brief` instead of `--current`. A recorded approval never gives an assistant new permission to act.

To introduce topics, follow the [working memory example](references/compaction.md#working-memory). On an existing project, try a disposable copy first. A working preview alone never changes your note. If the audit says `unsealed`, [compare the older note with a trusted copy](references/compaction.md#compatibility) before establishing a baseline.

## Start with Bridge

If the exhibit folder already has drafts, instructions or a note like `HANDOFF.md`, start here **before setting up Core**.

> Use Stelline Bridge to inspect the exhibit folder without changing it. Find the current handoff, unfinished work and anything that depends on these paths. Tell me what you can't determine. Stop after the assessment.

Choose how far to go. You can stop after any step.

1. **Inspect.** Confirm which note people actually update. If two notes disagree, settle that with the people using them before changing either.
2. **Try an overlay.** Ask for a reading guide in a private folder outside the project. Give a fresh chat `OVERLAY.md` and the original project. Can it spot the unit error and the pending review? If this works, keep the original workflow. To leave, stop using the overlay.
3. **Rehearse.** Ask Bridge to reuse the existing `HANDOFF.md` in a separate copy of the selected files. Compare `before/` with `trial/` and read `PLAN.md`. Check the proposed changes, who will be able to read new files, and how to undo the changes. The original project stays untouched.
4. **Consider moves only if needed.** For example, moving `label.md` to `proof/label.md` may affect a README link or a print job. Bridge can repair simple Markdown links. Check scripts, scheduled jobs and other projects separately. A larger [restructure](references/architecture.md#restructure-mode) needs a reviewed map of every affected path.
5. **Apply only the plan you approve.** Save open files, pause other writers and back up the full project, including local edits and new files. Keep the private rehearsal folder for recovery. If anything changed since rehearsal, review a fresh plan. After applying, repeat the walk test and the project's usual checks.

**To leave after adoption**, preview `rollback`. Approve the reversal only if it preserves later edits, such as the corrected unit. Afterward, run `check`. A completed rollback can show differences because it kept your corrections. If a new file prevents Bridge from checking links, keep both the file and the rehearsal folder while you review its use.

**If a write was interrupted**, preview `recover` and review the proposed repair before approving it. If Bridge cannot safely separate your edits from its own changes, keep both copies and reconcile them manually.

[Bridge commands and safety limits](references/bridge.md) · [Practice adoption and rollback on disposable files](evals/companions.md)

## Build a repeatable workflow

When every exhibit needs a label and a print proof, describe where you stop to check the work:

> Design a workflow for one exhibit. Check the label against the count before making a print proof. Check the proof against the approved label. Audio comes from a separate interview. Show me the proposed folders before creating them.

A **stage** is one job with a check at the end. The included [museum example](evals/fixtures/museum/) shows two paths through the work:

```text
claims/count.md        →  01_label  →  02_print
sources/interview.txt  →  audio
```

Each stage has a `CONTEXT.md` that answers four questions. Here's [the label stage](evals/fixtures/museum/01_label/CONTEXT.md):

| Question | Answer |
|---|---|
| What do I read? | `../claims/count.md`, relative to the stage folder |
| What do I do? | Write the gallery label. |
| What do I produce? | `output/label.md` |
| How do I check it? | Compare the count, year and unit with the approved claim. |

Number folders when order matters. Keep reusable rules separate from each exhibit's drafts. In a larger project, a [top-level CONTEXT.md](assets/templates/CONTEXT.md) explains how the stages fit together. Each person can open just the files needed for their job.

**Test the design on a copy.** After all three stages pass review, change the count. The label review is now **stale**, the print proof is **blocked** until the label is checked again, and audio stays **current**. The [checked stages exercise](references/continuity.md#optional-checked-stages) shows how to record and inspect those results. The helper relies on the inputs you list. A person still needs to judge the wording.

### Choose a shape that fits the work

ICM calls ordered steps a **sequence**, a folder of similar records a **shelf**, and a short index pointing to them a **catalog**. You can combine these three building blocks in five common ways:

| If you need to… | Use |
|---|---|
| Produce a label and proof in order | Pipeline |
| Keep one growing file per exhibit | Record library |
| Connect research notes and quotes to their sources | [Knowledge bundle](references/bundle-from-sources.md) |
| Show which teams supply and approve each piece | Context map |
| Find what a file change could affect | [System map](references/system-map.md) |

See [all five forms](references/forms.md) and the [blank templates](assets/templates/) when you need more structure. For everyday work, the test stays simple: **can someone open the folder, check the evidence and tell you the next safe action?**

## Optional tools

From the `stelline` folder on macOS or Linux, run `./stelline --help` to see the commands. Point them at your project folder. The tools use Python 3.9 or newer. Automated writes require a local filesystem with POSIX file locking.

| Task | Where to look |
|---|---|
| Set up a project, list the files to read, save a handoff or record a review | [Core: `init`, `pack`, `handoff`, `check`](references/continuity.md#optional-single-file-helper) |
| Check evidence and retained facts without writing | [Read-only audit](references/continuity.md#read-only-audit) |
| Preview, save and verify a summary | [Compaction commands](references/compaction.md#inspect-save-verify) |
| Practice migration and rollback from start to finish | [Disposable exercise](evals/companions.md) |
| Check links, draw a map, build an index or verify quotes | [Utilities in the kit](README.md#whats-inside) |
