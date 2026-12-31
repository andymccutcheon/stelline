# Stelline skills

Start with [**stelline**](../SKILL.md) and describe what you want to do. It can use any of the nine specialists below. All ten skills follow the same [memory and permission rules](../references/protocol.md).

| Skill | When to use it |
| --- | --- |
| [stelline-init](stelline-init.md) | Set up memory for a new project. |
| [stelline-bridge](stelline-bridge.md) | Inspect an existing project or rehearse a migration. |
| [stelline-start](stelline-start.md) | Resume work and check what changed since the last session. |
| [stelline-memory](stelline-memory.md) | Record a decision, correction or change in permissions. |
| [stelline-compact](stelline-compact.md) | Preview what to carry into the next session and what to leave in the project. |
| [stelline-audit](stelline-audit.md) | Check for stale evidence or conflicting instructions without editing files. |
| [stelline-pause](stelline-pause.md) | Save progress and the next step. |
| [stelline-wrap](stelline-wrap.md) | Check whether the work is complete and record any blockers. |
| [stelline-architect](stelline-architect.md) | Organize a repeatable workflow into stages, inputs and checks. |

## Install

For a client that accepts one skill, [use the full Stelline kit](../README.md#optional-skill-installation). The files in this folder depend on the rest of the kit.

For ten separate shortcuts, preview the installation from the root of a trusted checkout on macOS or Linux with Python 3.9+. Set `skills` to your client's skills directory.

```sh
skills="$HOME/.agents/skills"
./stelline skills install "$skills" --dry-run
```

If the destination and skill names look right, install and verify:

```sh
./stelline skills install "$skills"
./stelline skills verify "$skills"
```

[Example prompts](../USER-GUIDE.md#choose-a-skill) · [Install, upgrade or remove the suite](../USER-GUIDE.md#install-the-suite)
