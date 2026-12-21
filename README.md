# icm-lab

**ICM Lab** is an agent skill that designs any process, idea, or problem into an **ICM workspace** (folder structure as agent architecture), or restructures an existing folder, repo, or vault into one. It follows the open [Agent Skills](https://agentskills.io) format, so it works in any agent that reads `SKILL.md` (Codex, Gemini CLI, Hermes Agent, Claude Code, Cursor, GitHub Copilot and others) and in any model you hand the folder to.

This independent project builds on [icm-architect](https://github.com/RinDig/icm-architect/tree/8bc2f5610d3843b3ffa31a142effe6b6337fef3c) at `8bc2f56` and includes the local continuity prototype. The [MIT license](LICENSE) and Jake Van Clief’s original copyright notice are preserved.

ICM (Interpretable Context Methodology) replaces orchestration code with structure: numbered folders carry sequencing, hierarchy carries context scoping, plain markdown files carry state. One agent, reading the right files at the right moment, does the work of a multi-agent framework, and a person can open any folder and see what state the system is in.

- Paper: [Interpretable Context Methodology: Folder Structure as Agent Architecture](https://arxiv.org/abs/2603.16021) (Van Clief & McDermott)
- Community: [Clief Notes](https://www.skool.com/cliefnotes)

## Start small: make a project resumable

Ask **“Set up ICM here”** with this kit available, or use the [two-file manual instructions](references/continuity.md). For a new folder, the entire footprint is:

```text
AGENTS.md          Where to start
ICM-HANDOFF.md     Goal, progress, blocker, next action and evidence
```

Ask **“Continue”**, **“Pause here”** or **“Finish”**. With a different assistant, copy the folder and say **“Read AGENTS.md and continue.”** No chat history or service required. Reusing a workflow for a *new* project is different: start from blank templates, not a copy of someone's work.

Prefer a terminal? From this kit, point the optional helper at an existing folder:

```sh
python3 -IB scripts/icm.py init "/path/to/project"
python3 -IB scripts/icm.py handoff "/path/to/project"
```

Read existing instructions first. Setup is opt-in, not a migration. See [the guide](references/continuity.md) for adopting an existing handoff, recording checks, and trying the [museum example](evals/fixtures/museum/). No packages, database or background service. Automated writes require POSIX locks; the files work without Python.

## What it does

For larger workflows there are two design modes:

- **Build**: extracts the structure already present in how you describe your work (the stages, the checks, what's stable vs. per-run), picks a form, and scaffolds the smallest workspace that carries it.
- **Restructure**: audits an existing folder, classifies every file (catalog / contract / factory / product / dead), finds what points at each one, proposes a migration map for approval, then migrates and validates.

Every ICM is built from three primitives: a **sequence** (numbered steps, each one's output the next one's input), a **shelf** (a folder of same-shaped files), and a **catalog** (a small file that points down). The forms are recipes over them: **Pipeline**, **Record library**, **Knowledge bundle** (including one built from transcripts and research, with every quote checked against its source), **Context map**, and **System map**. They nest.

Every step ends at a **check** (a person, a script, or a small model) so a wrong turn is caught before the next step amplifies it. Every result is validated with the **walk test**: an agent with no memory must orient, act, and report status from the files alone.

The workspaces it builds are plain folders and markdown with `AGENTS.md` as the entry file, the name most agents read by default; an owner may request a pointer for another tool. Nothing in a workspace depends on one vendor.

## Optional skill installation

Do not overwrite an existing skill or a locally customized continuity suite. A separate checkout works without installing anything.

Keep the folder named `icm-lab`: a skill's name must match its folder. For a copy or upload, use only the tracked project files, not Git metadata or local working notes.

| Agent | Put the `icm-lab/` folder in |
|---|---|
| Codex | `~/.agents/skills/` (all projects) or `.agents/skills/` in a repo |
| Gemini CLI | `~/.gemini/skills/` or `~/.agents/skills/` |
| Hermes Agent | `~/.hermes/skills/`, or list `~/.agents/skills` under `skills.external_dirs` in its config |
| Claude Code | `~/.claude/skills/` or `.claude/skills/` in a project |
| Claude apps | zip the folder (the folder itself is the zip root) and upload it under Customize → Skills |
| Cursor, GitHub Copilot and other Agent Skills clients | that client's skills folder |
| Any other agent or model | give it the folder and say "use this skill", or paste `SKILL.md` and then each file it points you to |

One copy in `~/.agents/skills/` serves Codex and Gemini CLI, and Hermes can be pointed at it.

Then ask your agent to "ICM this", "structure this for agents", or "build me a workspace for X".

## What's inside

- `SKILL.md`: the method. Load it first; it routes to the rest.
- `references/`: the detail, read only when a step needs it.
- `assets/templates/`: blank starters a workspace copies.
- `scripts/`: optional standard-library Python. Run `icm.py` from the kit. Copy other helpers to `_tools/` only if needed. They check that links and input paths resolve, draw a workspace (or several) as one interactive graph, generate indexes, and check quotes against their sources. An agent without a shell can skip them.

## Verify the prototype

From the kit: `python3 -IB evals/verify.py --fixtures evals/fixtures --strict --json`. The offline suite makes disposable copies, not changes to your project. It does not measure real-world speed or guarantee an assistant follows instructions. See the [fresh-reader comparisons](evals/README.md) for results and limits. The held-out exercise matched ordinary Markdown; faster delivery and less human rework have not been demonstrated in live projects.

MIT licensed, like the protocol it serves.
