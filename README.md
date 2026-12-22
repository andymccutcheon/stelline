# Stelline

## Close the chat. Keep your place.

Stelline guides your AI assistant to record decisions, dead ends and next steps in Markdown you own. Switch models mid-project, check what changed and pick up from the last verified result.

> **v0.1.0 preview.** Start with Core for everyday handoffs. Compaction is optional and works alongside your assistant's own summaries. Bridge's workspace changes are experimental. Try the [disposable exercise](evals/companions.md) first. Back up unfinished work, including untracked files, before you approve a migration.

**[Start here: Stelline user guide](USER-GUIDE.md)** — Follow one museum label from the first draft to a fresh chat and final review.

Stelline is a portable [Agent Skill](https://agentskills.io) for setting up a project, organizing a repeatable workflow or adopting an existing workspace. It uses **Interpretable Context Methodology (ICM)**: numbered folders put steps in order, short instructions tell readers where to look, and Markdown records progress.

This independent project builds on [icm-architect](https://github.com/RinDig/icm-architect/tree/8bc2f5610d3843b3ffa31a142effe6b6337fef3c) at `8bc2f56`. The [MIT license](LICENSE) and Jake Van Clief’s original copyright notice are preserved.

- Paper: [Interpretable Context Methodology: Folder Structure as Agent Architecture](https://arxiv.org/abs/2603.16021) (Van Clief & McDermott)
- Community: [Clief Notes](https://www.skool.com/cliefnotes)

## Stelline Core: make a project resumable

Ask **“Set up Stelline here”** with this kit available, or use the [two-file manual instructions](references/continuity.md). For a new folder, the entire footprint is:

```text
AGENTS.md               Where to start
STELLINE-HANDOFF.md     Goal, progress, blocker, next action and evidence
```

Ask **“Continue”**, **“Pause here”** or **“Finish”**. With a different assistant, copy the folder and say **“Read AGENTS.md and continue.”** No chat history or service required. Reusing a workflow for a *new* project is different: start from blank templates, not a copy of someone's work.

**[Project memory is automatic by default](USER-GUIDE.md#keep-memory-current-as-you-work)** when you set up Stelline. The assistant chooses what to keep and updates the handoff at meaningful changes. Correct it, add a detail or request a preview whenever you like. To save only on request, choose `init --memory manual` at setup. Existing routes keep their rules. Updates depend on the assistant following the instructions; no service watches your chat.

Prefer a terminal? From the `stelline` folder on macOS or Linux, point the local command at an existing project folder:

```sh
./stelline init "/path/to/project"
./stelline handoff "/path/to/project"
```

`./stelline --help` lists the commands. For Core alone, copy `scripts/stelline.py` and run `python3 -IB stelline.py` with the same arguments. No installation is required.

**Already using an ICM workspace?** Follow the existing `AGENTS.md` route. Stelline keeps the current handoff, including `ICM-HANDOFF.md`, and understands the same ICM v2 markers. [Compatibility and setup details](references/continuity.md#existing-workspaces).

Read existing instructions first. Setup is opt-in. See [the guide](references/continuity.md) for adopting an existing handoff, recording checks, and trying the [museum example](evals/fixtures/museum/). No packages, database or background service. Automated writes require POSIX locks; the files work without Python.

## Two optional companions

- **[Stelline Compaction](references/compaction.md)** (`./stelline compact`) — “Show me what would survive compaction.” Preview the exact Markdown, see what was left out, and check the result against current files. Use [`--essentials`](references/compaction.md#choose-what-to-carry) to skip optional history. Works alongside a live session without changing it.
- **[Stelline Bridge](references/bridge.md)** (`./stelline bridge`) — “Let me try this on an unfinished project.” Start with a read-only assessment or an external overlay. Rehearse a change and its reversal before deciding whether to apply it.

[Try both on a disposable project](evals/companions.md). The original two-file workflow still works on its own.

## What it does

For larger workflows there are two design modes:

- **Build**: extracts the structure already present in how you describe your work (the stages, the checks, what's stable vs. per-run), picks a form, and scaffolds the smallest workspace that carries it.
- **Restructure**: audits an existing folder, classifies every file (catalog / contract / factory / product / dead), finds what points at each one, proposes a migration map for approval, then migrates and validates.

Stelline builds workflows from three ICM primitives: a **sequence** (numbered steps, each one's output the next one's input), a **shelf** (a folder of same-shaped files), and a **catalog** (a small file that points down). The forms are recipes over them: **Pipeline**, **Record library**, **Knowledge bundle** (including one built from transcripts and research, with every quote checked against its source), **Context map**, and **System map**. They nest.

Every step ends at a **check** (a person, a script, or a small model) so a wrong turn is caught before the next step amplifies it. Every result is validated with the **walk test**: an agent with no memory must orient, act, and report status from the files alone.

The workspaces it builds are plain folders and markdown with `AGENTS.md` as the entry file, the name most agents read by default; an owner may request a pointer for another tool. Nothing in a workspace depends on one vendor.

## Optional skill installation

Do not overwrite an existing skill or a locally customized continuity suite. A separate checkout works without installing anything.

Keep the folder named `stelline`: a skill's name must match its folder. Include `SKILL.md`, the guides, `LICENSE`, `references/`, `assets/`, `scripts/`, `evals/` and the `stelline` launcher. Leave out Git metadata and local working notes.

| Agent | Put the `stelline/` folder in |
|---|---|
| Codex | `~/.agents/skills/` (all projects) or `.agents/skills/` in a repo |
| Gemini CLI | `~/.gemini/skills/` or `~/.agents/skills/` |
| Hermes Agent | `~/.hermes/skills/`, or list `~/.agents/skills` under `skills.external_dirs` in its config |
| Claude Code | `~/.claude/skills/` or `.claude/skills/` in a project |
| Claude apps | zip the folder (the folder itself is the zip root) and upload it under Customize → Skills |
| Cursor, GitHub Copilot and other Agent Skills clients | that client's skills folder |
| Any other agent or model | give it the folder and say "use this skill", or paste `SKILL.md` and then each file it points you to |

One copy in `~/.agents/skills/` serves Codex and Gemini CLI, and Hermes can be pointed at it.

Then ask your agent to “Set up Stelline here”, “Structure this for agents” or “Build me a workspace for X”.

## What's inside

- `SKILL.md`: the method. Load it first; it routes to the rest.
- `references/`: the detail, read only when a step needs it.
- `assets/templates/`: blank starters a workspace copies.
- `stelline`: local command for Core, Compaction and Bridge. It requires a POSIX shell and Python 3.9 or newer.
- `scripts/`: optional standard-library Python. Core’s `stelline.py` works alone. Run `compact.py` and `bridge.py` from the trusted kit with their sibling modules. Copy the other utilities to `_tools/` only if needed. They check that links and input paths resolve, draw a workspace (or several) as one interactive graph, generate indexes, and check quotes against their sources. An agent without a shell can skip them.

## Verify the preview

From the kit: `python3 -IB evals/verify.py --fixtures evals/fixtures --strict --json`. Add `--companions` for the full suite, including a disposable Git exercise. The offline suite makes disposable copies, not changes to your project. It does not measure real-world speed or guarantee an assistant follows instructions. See the [fresh-reader comparisons](evals/README.md) for results and limits. The held-out exercise matched ordinary Markdown; faster delivery and less human rework have not been demonstrated in live projects.

## Contributing and security

See [Contributing](CONTRIBUTING.md) for tests and pull requests. Report vulnerabilities through the [security policy](SECURITY.md). Keep project notes and rehearsal copies private.

[MIT license](LICENSE).
