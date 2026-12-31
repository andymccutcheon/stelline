# ![Stelline — Optimized agent memory for long-running projects.](assets/stelline-header.jpg)

Your AI agent uses Stelline to record decisions, constraints and next steps in a Markdown file that stays with your project.

When you start a new session or switch models, the next agent can check what changed and resume the task without loading the full conversation.

**[Try it in two chats](#try-it-in-two-chats)** · [User guide](USER-GUIDE.md) · [Terminal quick start](#terminal-quick-start) · [Browse all 10 skills](skills/README.md) · [Verification](#verification)

## What a fresh chat can tell you

You and your assistant spot a mistake in a museum label. You fix it after closing the chat. The next day, you open the project with a different assistant.

> **You:** Can I send the label to print?
>
> **Assistant:** Hold off. Yesterday’s draft said **38,400 birds**. I checked `label.md` against `count.md`, and both now say **38,400 nesting pairs**. The curator still needs to approve the correction.

The handoff preserves the approval requirement. Checking the files keeps yesterday’s mistake off today’s to-do list.

| What you want to do | Where to start |
| --- | --- |
| Resume work with a different assistant | [Core: try a handoff](#try-it-in-two-chats) |
| Check what a summary would leave out | [Compaction: preview a summary](#preview-a-shorter-summary) |
| Focus on one task without losing project history | [Try the working view](references/compaction.md#working-memory) |
| Try Stelline on work already in progress | [Bridge: inspect an existing project](#bring-an-existing-project) |
| Run the same process with new inputs | [Build a repeatable workflow](#build-a-repeatable-workflow) |

## Try it in two chats

You need an assistant that can read and edit local files. **Stelline Core** requires no installation, database or background service.

### 1. Set up a practice folder

- [Download Stelline as a ZIP](https://github.com/andymccutcheon/stelline/archive/refs/heads/main.zip). Unzip it and name the folder `stelline`.
- Create an empty folder called `Tern exhibit` beside it.

Give your assistant access to both folders and ask:

> Read `SKILL.md` in `stelline`. Set up Stelline Core in the empty `Tern exhibit` folder.

Core adds two files to `Tern exhibit`:

- **`AGENTS.md`** tells the next assistant where to start and when to update memory.
- **`STELLINE-HANDOFF.md`** records progress, decisions, open questions and the files to check.

### 2. Compare two files

In the same chat, ask:

> In `Tern exhibit`, create `count.md` with the text “2024: 38,400 nesting pairs.” Create `label.md` with “2024: 38,400 birds.” Compare them and leave the draft as written. The curator must review the correction. Do not send anything to print.

Check `STELLINE-HANDOFF.md` for the mismatch, the pending review and both filenames. Your assistant should record them automatically.

### 3. Change a file and switch chats

Close the chat. In `label.md`, replace “birds” with “nesting pairs” and save the file. Leave the handoff alone.

Start a fresh chat in `Tern exhibit`, with a different model if you like. Give it only this prompt:

> Read `AGENTS.md` and continue. Can I send the label to print? Show me which files you checked. Leave everything unchanged.

**Check the answer.** The assistant should spot the correction and flag the pending review.

[Finish the exercise with a curator review](USER-GUIDE.md#4-finish-after-review) · [Troubleshoot a missed handoff](USER-GUIDE.md#3-try-a-fresh-chat)

## How automatic memory works

**New projects use automatic memory by default.** Your assistant records decisions, failed approaches, permission changes and next steps at natural breaks. No need to tag messages or approve each update.

You can step in at any time:

- “Remember that these numbers are provisional.”
- “Correction: the curator reviews the label, and the editor reviews the audio.”
- “Show me what the next assistant will see. Preview only.”
- “Don’t update memory for this task.”

Choose [manual memory](references/continuity.md#memory-setting) to save only on request. Existing projects keep their settings.

Updates depend on your assistant following the instructions and having write access. Stelline doesn’t monitor your chat or start sessions. A past permission in a handoff never authorizes a new action. Keep secrets and private logs out of project memory.

## Preview a shorter summary

When a chat gets long, ask your assistant to use **Stelline Compaction**:

> Preview the essentials for a new chat. Keep the printing restriction word for word. Tell me what you left out and flag anything that changed.

Inspect the exact text, pin a detail or verify a saved copy against current files. The preview leaves your project and chat untouched. Saving a copy needs your permission.

**For long projects**, try the optional [working view](references/compaction.md#working-memory). Ask “Show me the label decisions and everything that still limits what I can do. Leave the audio history in the handoff.” The assistant can use reviewed topics to bring back related facts and their dependencies. Untagged decisions stay visible. You can still inspect the complete history.

If a past approval keeps resurfacing, the assistant can link that discussion to the exact restriction in force today. If the restriction changes, Stelline asks for another review. A large preview can be read in [whole-record pages](references/compaction.md#budgets-and-recovery).

[Choose what to keep](references/compaction.md#choose-what-to-carry) · [Preview, save and verify a summary](references/compaction.md#inspect-save-verify)

## Bring an existing project

Give your assistant access to both folders: Stelline and your existing project. Start with a read-only inspection:

> Inspect this project with Stelline Bridge. Show me where progress is recorded and how a new assistant would resume. Leave the project untouched.

**Bridge** can also create a reading guide outside your project or rehearse changes on an isolated copy of selected files.

**Migration is experimental.** Back up unfinished work, including untracked files. Review the proposed changes and rollback plan. Applying the plan, rolling it back and recovering from an interruption each require separate approval.

[Bridge safeguards and recovery](references/bridge.md) · [Practice a migration and rollback](evals/companions.md)

## Build a repeatable workflow

Ask “Structure this project for agents.” Stelline can organize work into stages with their own inputs, outputs and checks.

In the [museum example](evals/fixtures/museum/), a change to the survey count means the label needs another review. The print proof must wait. Audio work can continue because it uses a separate interview.

[Design a workflow](USER-GUIDE.md#build-a-repeatable-workflow) · [Explore five workspace patterns](references/forms.md) · [Try the stage checks](references/continuity.md#optional-checked-stages)

## Terminal quick start

On macOS or Linux with Git and Python 3.9 or newer, run this in an empty directory:

```sh
git clone https://github.com/andymccutcheon/stelline.git
cd stelline
project="$(mktemp -d)"
printf 'Practice project: %s\n' "$project"
./stelline init "$project"
./stelline handoff "$project"
```

The report should show `automatic` and `idle`. Use the temporary folder it prints in place of `Tern exhibit` for [the label exercise](#2-compare-two-files).

For manual memory, replace the `init` line with `./stelline init "$project" --memory manual`. Running setup again preserves existing settings.

<details>
<summary>Using a text editor, standalone Python or an existing ICM workspace</summary>

You can [set up both files in a text editor](references/continuity.md#with-just-a-text-editor). The optional Python tools use the standard library and need a local filesystem with POSIX locking for writes.

For Core alone, copy [scripts/stelline.py](scripts/stelline.py) and run `python3 -IB stelline.py` with the same arguments. Compaction and Bridge need their sibling modules in the kit.

For an ICM v2 workspace, follow its `AGENTS.md` instructions. Stelline keeps the current handoff, including `ICM-HANDOFF.md`. Older automation can use `scripts/icm.py` alongside `scripts/stelline.py`. [Read the compatibility notes](references/continuity.md#existing-workspaces).

</details>

## Optional skill installation

You can use all ten workflows through [one skill](SKILL.md). If your assistant supports [Agent Skills](https://agentskills.io) in sibling folders, one command also installs [nine direct shortcuts](skills/README.md) alongside `stelline`. Both use the same [protocol](references/protocol.md).

From a trusted copy of the kit, choose your client's skills directory. For example, if it uses `~/.agents/skills`:

```sh
./stelline skills install "$HOME/.agents/skills"
```

This adds skills only. **You choose which projects use Stelline.** In a new practice folder, ask “Set up Stelline here.” For work in progress, start with “Inspect this project with Stelline Bridge. Leave it untouched.”

[Choose a skill](USER-GUIDE.md#choose-a-skill) · [Preview, verify or remove an installation](USER-GUIDE.md#install-the-suite)

<details>
<summary>Installation locations for Codex, Claude, Gemini CLI, Hermes and other assistants</summary>

For a single-skill upload, build a clean copy from the kit folder on macOS or Linux with Python 3.9 or newer:

```sh
bundle="$(python3 -IB -c 'import pathlib, tempfile; print(pathlib.Path(tempfile.mkdtemp()).resolve())')"
./stelline skills install "$bundle"
printf 'Upload this folder: %s/stelline\n' "$bundle"
```

After a successful install, upload only the printed `stelline/` folder. It includes all ten workflows and their shared files. The installer skips Git metadata, private notes, the experimental adapter and the three manual evaluation cases.

Without Python, use a fresh [source ZIP](https://github.com/andymccutcheon/stelline/archive/refs/heads/main.zip). Rename the extracted folder to `stelline` and keep only the top-level guides, `SKILL.md`, `LICENSE`, the `stelline` launcher, `skills/`, `assets/`, `scripts/`, `references/` and `evals/`. This copy includes the manual exercises. Preserve any existing skill or customized workflow.

| Assistant | Where to put the `stelline` folder |
| --- | --- |
| Codex | `~/.agents/skills/` or `.agents/skills/` in a repository |
| Claude Code | `~/.claude/skills/` or `.claude/skills/` in a project |
| Claude apps | Zip the folder with `stelline/` at the root and upload it under Customize → Skills |
| Gemini CLI | `~/.gemini/skills/` or `~/.agents/skills/` |
| Hermes Agent | `~/.hermes/skills/` or a directory listed in `skills.external_dirs` |
| Cursor, GitHub Copilot and other Agent Skills clients | Your client's skills folder |

In an empty practice folder, ask “Set up Stelline here.”

</details>

## What's inside

- [SKILL.md](SKILL.md) guides the assistant through the tasks in the [user guide](USER-GUIDE.md).
- [The command-line tool](stelline) runs Core, Compaction and Bridge. Run `./stelline --help` or [browse the commands](USER-GUIDE.md#optional-tools).
- [Templates](assets/templates/) and [operating guides](references/) cover handoffs and larger workflows.
- [Utilities](scripts/) can [check links](scripts/links.py), [draw a workspace map](scripts/viz.py), [build an index](scripts/index.py) and [verify quotes](scripts/quotes.py). The map embeds note contents and loads two JavaScript libraries from a CDN when opened.
- The [experimental OpenCode adapter](https://github.com/andymccutcheon/stelline/tree/main/adapters/opencode) runs from a source checkout. The skill installer leaves it out.

## Verification

The [preview tests](evals/README.md) cover interrupted writes, competing edits, changed evidence and repeated summaries.

In a [ten-case comparison](evals/transfer.md), readers using Stelline and readers using ordinary Markdown each scored 10/10. Both groups reported 41 file reads. Real-world time savings remain unmeasured.

<details>
<summary>Run the offline checks on disposable projects</summary>

Run from the kit folder. The full suite tests skill installation and uses Git for a temporary test repository. Omit `--companions` for Core alone.

```sh
python3 -IB evals/verify.py --fixtures evals/fixtures --strict --json --companions
python3 -IB scripts/links.py .
```

</details>

## Contributing and security

[Contribute a change](CONTRIBUTING.md) or [report a vulnerability privately](SECURITY.md). Use fictional examples to keep project notes and rehearsal copies private.

## Background and license

Stelline takes its name from Dr. Ana Stelline, the memory designer in *Blade Runner 2049*.

Stelline builds on [icm-architect at `8bc2f56`](https://github.com/RinDig/icm-architect/tree/8bc2f5610d3843b3ffa31a142effe6b6337fef3c). This independent project preserves Jake Van Clief’s original copyright notice and the [MIT license](LICENSE).

[Interpretable Context Methodology (ICM) by Van Clief and McDermott](https://arxiv.org/abs/2603.16021) · [Clief Notes community](https://www.skool.com/cliefnotes)
